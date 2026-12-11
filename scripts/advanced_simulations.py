"""
advanced_simulations.py - Bonus B3 (Monte Carlo) and B4 (Markowitz Efficient Frontier) on REAL fund NAVs.

Replaces the earlier versions whose code was missing from the notebook. These run on real
mfapi.in NAVs (via scripts/real_fund_lab.py), not on the simulated table, so correlations,
fat tails and crash behaviour are genuine.

Method (kept deliberately simple so it can be explained in an interview):
  * Window: last 5 years of daily returns, common dates only.
  * Markowitz: long-only, fully invested, max 40% in any one fund. Annualised mean = daily mean x 252,
    covariance x 252. Frontier solved with SLSQP; 20,000 random portfolios shown for context.
  * Monte Carlo: Rs 10,000/month SIP for 10 years. Each month draws a random 21-trading-day block of
    the portfolio's real daily returns (block bootstrap, 10,000 paths, seed 42).

Limits (say these out loud): the window is only 5 years and includes a strong mid/small-cap run, so
past mean returns are optimistic and noisy; the optimiser is in-sample; bootstrapping assumes the
return distribution of 2021-2026 repeats; the 40% cap forces at least 60% into equity when the only
debt fund is capped, which is why the 60/40 reference sits close to the optimum.

Outputs:
  reports/adv_analytics/06_monte_carlo_nav_projection.png
  reports/adv_analytics/07_markowitz_efficient_frontier.png
  data/processed/real_frontier_weights.csv
  data/processed/real_monte_carlo_summary.csv
Run:  python scripts/advanced_simulations.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from real_fund_lab import (BASE, PROC, RF, TD, SIP_AMOUNT, adjust_unit_changes, load_real_navs,
                           series_by_code)

OUT = BASE / "reports" / "adv_analytics"
YEARS, MAX_W, N_RANDOM = 5, 0.40, 20_000
SIP_YEARS, N_SIMS, BLOCK, SEED = 10, 10_000, 21, 42


def get_returns():
    df, _ = adjust_unit_changes(load_real_navs())
    S = series_by_code(df)
    meta = df.groupby("amfi_code")[["fund", "category"]].first()
    prices = pd.DataFrame(S).dropna()
    R = prices.pct_change().dropna()
    R = R.loc[R.index[-1] - pd.DateOffset(years=YEARS):]
    cats = {c: "Equity" for c in S}
    return R, cats


# ------------------------------------------------------------ Markowitz
def frontier(R: pd.DataFrame):
    mu, cov = R.mean().values * TD, R.cov().values * TD
    n = len(mu)
    if n * MAX_W < 1 or len(R) < BLOCK:
        raise ValueError("The appendix needs enough eligible assets and shared history")
    perf = lambda w: (float(w @ mu), float(np.sqrt(w @ cov @ w)))
    bounds, w0 = [(0, MAX_W)] * n, np.ones(n) / n
    full = {"type": "eq", "fun": lambda w: w.sum() - 1}

    def solve(obj, extra=()):
        result = minimize(obj, w0, method="SLSQP", bounds=bounds, constraints=[full, *extra])
        if not result.success or not np.isclose(result.x.sum(), 1) or not np.isfinite(result.fun):
            raise ValueError(f"No feasible appendix allocation was found: {result.message}")
        return result.x

    w_min = solve(lambda w: w @ cov @ w)
    w_max = solve(lambda w: -(perf(w)[0] - RF) / perf(w)[1])
    top = np.sort(mu)[::-1]
    hi = MAX_W * top[0] + MAX_W * top[1] + (1 - 2 * MAX_W) * top[2] if n >= 3 else top[0]
    curve = []
    for t in np.linspace(perf(w_min)[0], hi * 0.999, 40):
        try:
            res = minimize(lambda w: w @ cov @ w, w0, method="SLSQP", bounds=bounds,
                           constraints=[full, {"type": "eq", "fun": lambda w, t=t: w @ mu - t}])
            if res.success:
                curve.append(perf(res.x))
        except Exception:
            pass
    rng = np.random.default_rng(SEED)
    W = rng.dirichlet(np.ones(n), N_RANDOM)
    W = W[(W <= MAX_W).all(axis=1)]
    rp = np.array([perf(w) for w in W])
    return dict(mu=mu, cov=cov, w_min=w_min, w_max=w_max, curve=np.array(curve), rand=rp, perf=perf)


def reference_weights(R, cats):
    eq = [c for c in R.columns if cats[c] == "Equity"]
    debt = [c for c in R.columns if cats[c] == "Debt"]
    w = pd.Series(0.0, index=R.columns)
    if eq and debt:
        w[eq] = 0.60 / len(eq)
        w[debt] = 0.40 / len(debt)
    return w, eq, debt


def plot_frontier(R, F, w60, cats):
    fig, ax = plt.subplots(figsize=(10, 6.2))
    sc = ax.scatter(F["rand"][:, 1] * 100, F["rand"][:, 0] * 100, c=(F["rand"][:, 0] - RF) / F["rand"][:, 1],
                    cmap="viridis", s=6, alpha=0.5)
    plt.colorbar(sc, ax=ax, label="Sharpe ratio")
    ax.plot(F["curve"][:, 1] * 100, F["curve"][:, 0] * 100, color="#d62728", lw=2.2, label="Efficient frontier (max 40% per fund)")
    for i, name in enumerate(R.columns):
        v, r = np.sqrt(F["cov"][i, i]) * 100, F["mu"][i] * 100
        ax.scatter(v, r, marker="o", s=70, color="white", edgecolor="black", zorder=5)
        ax.annotate(str(name), (v, r), textcoords="offset points", xytext=(6, 5), fontsize=8)
    for w, lab, m, col in [(F["w_max"], "Max Sharpe", "*", "gold"), (F["w_min"], "Min volatility", "D", "cyan")]:
        r, v = F["perf"](w)
        ax.scatter(v * 100, r * 100, marker=m, s=220, color=col, edgecolor="black", zorder=6, label=lab)
    ax.set_xlim(-0.5, max(F["rand"][:, 1].max(), np.sqrt(np.diag(F["cov"])).max()) * 100 + 4)
    ax.set_xlabel("Annualised volatility (%)")
    ax.set_ylabel("Annualised mean return (%)")
    ax.set_title(f"REAL NAV inputs — in-sample Markowitz frontier (up to {YEARS} years)")
    ax.legend(loc="lower right", fontsize=8)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "07_markowitz_efficient_frontier.png", dpi=150)
    plt.close(fig)


# ------------------------------------------------------------ Monte Carlo
def monthly_factors(port_r: pd.Series):
    L = np.concatenate([[0], np.log1p(port_r.values).cumsum()])
    return np.exp(L[BLOCK:] - L[:-BLOCK])  # compound growth of each 21-day block


def simulate_sip(port_r: pd.Series, rng):
    F = monthly_factors(port_r)
    months = SIP_YEARS * 12
    starts = rng.integers(0, len(F), size=(N_SIMS, months))
    V, paths = np.zeros(N_SIMS), np.empty((N_SIMS, months))
    for m in range(months):
        V = (V + SIP_AMOUNT) * F[starts[:, m]]
        paths[:, m] = V
    return paths


def plot_mc(results, invested, benchmark_corpus):
    fig, axes = plt.subplots(1, len(results), figsize=(6.2 * len(results), 5.4), sharey=True)
    axes = np.atleast_1d(axes)
    x = np.arange(1, SIP_YEARS * 12 + 1) / 12
    for ax, (name, paths) in zip(axes, results.items()):
        q = np.percentile(paths, [5, 25, 50, 75, 95], axis=0) / 1e5
        ax.fill_between(x, q[0], q[4], color="#1f77b4", alpha=0.15, label="5th-95th percentile")
        ax.fill_between(x, q[1], q[3], color="#1f77b4", alpha=0.30, label="25th-75th percentile")
        ax.plot(x, q[2], color="#1f77b4", lw=2.2, label="Median")
        ax.plot(x, np.arange(1, len(x) + 1) * SIP_AMOUNT / 1e5, color="black", ls="--", label="Money invested")
        ax.plot(x, benchmark_corpus / 1e5, color="#2ca02c", ls=":", lw=2, label=f"SIP at {RF:.1%} (deposit-like)")
        ax.set_title(name)
        ax.set_xlabel("Years")
        ax.grid(alpha=0.25)
    axes[0].set_ylabel("Corpus (Rs lakh)")
    axes[0].legend(fontsize=8, loc="upper left")
    fig.suptitle(f"SIMULATED — Rs {SIP_AMOUNT:,}/month for {SIP_YEARS} years, {N_SIMS:,} paths resampled from real returns", y=1.0)
    fig.tight_layout()
    fig.savefig(OUT / "06_monte_carlo_nav_projection.png", dpi=150)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    R, cats = get_returns()
    print(f"Window: {R.index[0].date()} to {R.index[-1].date()} | {len(R)} days | funds: {list(R.columns)}")

    F = frontier(R)
    w60, eq, debt = reference_weights(R, cats)
    rows = []
    for name, w in [("Max Sharpe (max 40%/fund)", F["w_max"]), ("Min volatility", F["w_min"])]:
        r, v = F["perf"](np.asarray(w))
        rows.append(dict(portfolio=name, ann_mean_return=r, ann_vol=v, sharpe=(r - RF) / v,
                         **{str(c): round(x, 3) for c, x in zip(R.columns, w)}))
    fw = pd.DataFrame(rows)
    fw.round(4).to_csv(PROC / "real_frontier_weights.csv", index=False)
    plot_frontier(R, F, w60, cats)

    rng = np.random.default_rng(SEED)
    port = {"100% equity (equal weight)": R[eq].mean(axis=1) if eq else R.mean(axis=1)}
    if eq and debt:
        port["60/40 equity/debt"] = R @ w60
    months = SIP_YEARS * 12
    r_m = RF / 12
    bench = SIP_AMOUNT * (((1 + r_m) ** np.arange(1, months + 1) - 1) / r_m) * (1 + r_m)
    invested = SIP_AMOUNT * months
    results, summ = {}, []
    for name, pr in port.items():
        paths = simulate_sip(pr, rng)
        results[name] = paths
        end = paths[:, -1]
        summ.append(dict(portfolio=name, invested=invested, p5=np.percentile(end, 5), p25=np.percentile(end, 25),
                         median=np.median(end), p75=np.percentile(end, 75), p95=np.percentile(end, 95),
                         prob_below_invested=(end < invested).mean(), prob_below_deposit_like=(end < bench[-1]).mean()))
    sm = pd.DataFrame(summ)
    sm.round(4).to_csv(PROC / "real_monte_carlo_summary.csv", index=False)
    plot_mc(results, invested, bench)

    pd.set_option("display.width", 220, "display.max_columns", 30)
    print("\nPortfolios (annualised, in-sample):\n", fw.round(3).to_string(index=False))
    print(f"\nMonte Carlo ({N_SIMS:,} paths, Rs {SIP_AMOUNT:,}/month for {SIP_YEARS}y; invested Rs {invested:,}):\n",
          sm.round(3).to_string(index=False))
    print(f"Deposit-like corpus at {RF:.1%}: Rs {bench[-1]:,.0f}")


if __name__ == "__main__":
    main()
