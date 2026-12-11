"""
compute_metrics.py — Single-source-of-truth performance metric computations.

Reads cleaned data from data/processed/ and fund_performance/, computes all
required metrics (CAGR, Sharpe, Sortino, Alpha/Beta, VaR, CVaR, Max Drawdown),
and runs a reconciliation check against existing scorecard CSVs.

Conventions:
    - CAGR uses 365.25 / calendar_days (calendar-day annualisation)
    - Sharpe / Sortino use 252 trading days for annualisation
    - Risk-free rate = 6.5% p.a. (0.065), compounded to a daily rate (same as notebook 04)
    - Sortino downside deviation = std of negative daily returns (same as notebook 04)
    - Alpha = annualised OLS intercept (x252) of fund vs NIFTY100 daily returns (same as notebook 04)
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# ── Constants ──────────────────────────────────────────────────────────────────
RISK_FREE_RATE = 0.065  # 6.5% p.a.
TRADING_DAYS = 252
DAILY_RF = (1 + RISK_FREE_RATE) ** (1 / TRADING_DAYS) - 1
BENCHMARK_KEY = "NIFTY100"       # common benchmark for every fund, as in notebook 04
BENCHMARK_FALLBACK = "NIFTY50"
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
PERF_DIR = BASE_DIR / "fund_performance"


# ── Metric Functions ──────────────────────────────────────────────────────────

def calculate_cagr(first_nav: float, last_nav: float, calendar_days: int) -> float:
    """CAGR using calendar-day annualisation: (last/first)^(365.25/days) - 1"""
    if calendar_days <= 0 or first_nav <= 0:
        return np.nan
    years = 365.25 / calendar_days
    return (last_nav / first_nav) ** years - 1


def calculate_sharpe_ratio(daily_returns: pd.Series) -> float:
    """Annualised Sharpe = (mean_excess * 252) / (std * sqrt(252))"""
    excess = daily_returns - DAILY_RF
    ann_mean = excess.mean() * TRADING_DAYS
    ann_std = daily_returns.std() * np.sqrt(TRADING_DAYS)
    if ann_std == 0:
        return np.nan
    return ann_mean / ann_std


def calculate_sortino_ratio(daily_returns: pd.Series) -> float:
    """Annualised Sortino = (mean_excess * 252) / (std of negative daily returns * sqrt(252))"""
    excess = daily_returns - DAILY_RF
    ann_mean = excess.mean() * TRADING_DAYS
    downside = daily_returns[daily_returns < 0]
    if len(downside) < 2:
        return np.nan
    ann_downside_std = downside.std() * np.sqrt(TRADING_DAYS)
    if ann_downside_std == 0:
        return np.nan
    return ann_mean / ann_downside_std


def calculate_alpha_beta(fund_returns: pd.Series, benchmark_returns: pd.Series):
    """OLS regression: fund_return = alpha + beta * benchmark_return. Alpha is annualised (x252)."""
    aligned = pd.concat([fund_returns, benchmark_returns], axis=1).dropna()
    if len(aligned) < 30:
        return np.nan, np.nan
    aligned.columns = ["fund", "bench"]
    cov_matrix = np.cov(aligned["fund"], aligned["bench"])
    var_bench = cov_matrix[1, 1]
    if var_bench == 0:
        return np.nan, np.nan
    beta = cov_matrix[0, 1] / var_bench
    alpha = (aligned["fund"].mean() - beta * aligned["bench"].mean()) * TRADING_DAYS
    return alpha, beta


def calculate_var_95(daily_returns: pd.Series) -> float:
    """Historical 95% Value at Risk (5th percentile of daily returns)"""
    return float(np.percentile(daily_returns.dropna(), 5))


def calculate_cvar_95(daily_returns: pd.Series) -> float:
    """Conditional VaR (Expected Shortfall) — mean of returns below VaR_95"""
    var_95 = calculate_var_95(daily_returns)
    tail = daily_returns[daily_returns <= var_95]
    return float(tail.mean()) if len(tail) > 0 else var_95


def calculate_max_drawdown(nav_series: pd.Series):
    """Maximum drawdown and the date it occurred"""
    running_max = nav_series.cummax()
    drawdown = (nav_series - running_max) / running_max
    max_dd = drawdown.min()
    worst_date = drawdown.idxmin()
    return float(max_dd), worst_date


# ── Main Pipeline ─────────────────────────────────────────────────────────────

def run_metrics():
    """Compute all metrics for all 40 funds and reconcile against existing CSVs."""

    # Load data
    nav_df = pd.read_csv(DATA_DIR / "02_nav_history.csv", parse_dates=["date"])
    fund_master = pd.read_csv(DATA_DIR / "01_fund_master.csv")
    benchmark_df = pd.read_csv(DATA_DIR / "10_benchmark_indices.csv", parse_dates=["date"])

    nav_df = nav_df.sort_values(["amfi_code", "date"])
    nav_df["daily_return"] = nav_df.groupby("amfi_code")["nav"].pct_change()

    # Merge fund metadata
    fund_bench = fund_master[["amfi_code", "scheme_name", "category", "expense_ratio_pct", "benchmark"]]

    # Prepare benchmark returns (use NIFTY100 as default)
    # 10_benchmark_indices.csv is LONG format (date, index_name, close_value): pivot to one column per index
    bench_wide = benchmark_df.pivot(index="date", columns="index_name", values="close_value").sort_index()
    bench_returns = {name: bench_wide[name].dropna().pct_change().dropna() for name in bench_wide.columns}

    results = []
    codes = nav_df["amfi_code"].unique()
    logging.info(f"Computing metrics for {len(codes)} funds ...")

    for code in codes:
        fund_nav = nav_df[nav_df["amfi_code"] == code].copy()
        fund_nav = fund_nav.set_index("date").sort_index()
        fund_info = fund_master[fund_master["amfi_code"] == code]
        if fund_info.empty or len(fund_nav) < 30:
            continue
        info = fund_info.iloc[0]

        nav_series = fund_nav["nav"]
        ret_series = fund_nav["daily_return"].dropna()

        # CAGR for multiple horizons
        last_nav = nav_series.iloc[-1]
        last_date = nav_series.index[-1]
        cagrs = {}
        for label, years in [("1y", 1), ("3y", 3), ("5y", 5)]:
            cutoff = last_date - pd.DateOffset(years=years)
            subset = nav_series[nav_series.index >= cutoff]
            if len(subset) > 1:
                days = (subset.index[-1] - subset.index[0]).days
                cagrs[label] = calculate_cagr(subset.iloc[0], subset.iloc[-1], days)
            else:
                cagrs[label] = np.nan

        sharpe = calculate_sharpe_ratio(ret_series)
        sortino = calculate_sortino_ratio(ret_series)

        # Alpha / Beta vs the common benchmark (NIFTY100, fallback NIFTY50), as in notebook 04
        bench_name = BENCHMARK_KEY if BENCHMARK_KEY in bench_returns else BENCHMARK_FALLBACK
        if bench_name in bench_returns:
            alpha, beta = calculate_alpha_beta(ret_series, bench_returns[bench_name])
        else:
            alpha, beta = np.nan, np.nan

        max_dd, worst_date = calculate_max_drawdown(nav_series)

        results.append({
            "amfi_code": code,
            "scheme_name": info["scheme_name"],
            "category": info["category"],
            "expense_ratio_pct": info["expense_ratio_pct"],
            "cagr_1y": cagrs["1y"],
            "cagr_3y": cagrs["3y"],
            "cagr_5y": cagrs["5y"],
            "sharpe_ratio": sharpe,
            "sortino_ratio": sortino,
            "alpha": alpha,
            "beta": beta,
            "max_drawdown": max_dd,
            "worst_dd_date": worst_date,
        })

    scorecard = pd.DataFrame(results)

    # Ranking (percentile ranks)
    scorecard["rank_3yr_ret"] = scorecard["cagr_3y"].rank(pct=True) * 100
    scorecard["rank_sharpe"] = scorecard["sharpe_ratio"].rank(pct=True) * 100
    scorecard["rank_alpha"] = scorecard["alpha"].rank(pct=True) * 100
    scorecard["rank_expense"] = scorecard["expense_ratio_pct"].rank(pct=True, ascending=False) * 100
    # max_drawdown is negative (e.g. -0.05 is better than -0.40), so a HIGHER value must get a HIGHER rank
    scorecard["rank_max_dd"] = scorecard["max_drawdown"].rank(pct=True, ascending=True) * 100

    # Composite score: 30% Returns, 25% Sharpe, 20% Alpha, 15% Expense, 10% Drawdown
    scorecard["fund_score"] = (
        0.30 * scorecard["rank_3yr_ret"]
        + 0.25 * scorecard["rank_sharpe"]
        + 0.20 * scorecard["rank_alpha"]
        + 0.15 * scorecard["rank_expense"]
        + 0.10 * scorecard["rank_max_dd"]
    )

    scorecard = scorecard.sort_values("fund_score", ascending=False)

    logging.info(f"Scorecard computed for {len(scorecard)} funds.")
    logging.info(f"Top 3 funds by composite score:")
    for _, row in scorecard.head(3).iterrows():
        logging.info(f"  {row['scheme_name']}: score={row['fund_score']:.2f}")

    # ── Reconciliation ────────────────────────────────────────────────────────
    existing_scorecard = PERF_DIR / "fund_scorecard.csv"
    if existing_scorecard.exists():
        ref = pd.read_csv(existing_scorecard)
        logging.info(f"\n--- Reconciliation against {existing_scorecard.name} ---")
        merged = ref.merge(scorecard, on="amfi_code", suffixes=("_ref", "_new"))
        tolerance = 1e-4
        all_pass = True
        for col in ["sharpe_ratio", "sortino_ratio", "alpha", "beta"]:
            ref_col = f"{col}_ref"
            new_col = f"{col}_new"
            if ref_col in merged.columns and new_col in merged.columns:
                diff = (merged[ref_col] - merged[new_col]).abs()
                max_diff = diff.max()
                if max_diff > tolerance:
                    logging.warning(f"  {col}: max diff = {max_diff:.6f} EXCEEDS tolerance {tolerance}")
                    all_pass = False
                else:
                    logging.info(f"  {col}: max diff = {max_diff:.8f} ✓")

        if all_pass:
            logging.info("[SUCCESS] All metrics reconciled within tolerance!")
        else:
            logging.warning("[WARNING] Some metrics exceeded tolerance — review needed.")
    else:
        logging.info("No existing scorecard found for reconciliation — skipping.")

    # ── Export returns_computed.csv ────────────────────────────────────────────
    returns_out = nav_df[["date", "amfi_code", "daily_return"]].dropna()
    returns_out.to_csv(DATA_DIR / "returns_computed.csv", index=False)
    logging.info(f"Exported returns_computed.csv ({len(returns_out)} rows)")

    logging.info("compute_metrics.py completed successfully.")


if __name__ == "__main__":
    run_metrics()
