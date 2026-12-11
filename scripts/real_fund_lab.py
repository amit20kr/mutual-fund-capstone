"""
real_fund_lab.py - Analytics on REAL mutual fund NAVs (mfapi.in).

Why this exists: the fund-level NAV table in the main database is simulated (see
reports/Data_Realism_Report.md). This module runs the same kind of analytics on real
NAVs so every number it prints is defensible.

Inputs  (auto-detected, any that exist are used):
  data/raw/live_fetched_all_schemes.csv   - created by scripts/live_nav_fetch.py
  data/raw/real_funds_nav.csv             - created by scripts/fetch_real_funds.py (optional, adds more funds + Nifty 50 benchmark proxy)

Outputs:
  fund_performance/real_funds_scorecard.csv
  data/processed/real_sip_xirr.csv
  data/processed/real_rolling_returns.csv
  data/processed/real_correlation.csv
  data/processed/real_calendar_year_returns.csv
  data/processed/real_nav_adjustments.csv   (data-quality log: NAV unit changes that were back-adjusted)

Run:  python scripts/real_fund_lab.py
"""
import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, stats

warnings.filterwarnings("ignore")

BASE = Path(__file__).resolve().parent.parent
RAW, PROC, PF = BASE / "data" / "raw", BASE / "data" / "processed", BASE / "fund_performance"
NAV_FILES = ["live_fetched_all_schemes.csv", "real_funds_nav.csv"]
RF = 0.065          # annual risk-free rate (same assumption as the rest of the project)
TD = 252            # trading days per year
SIP_AMOUNT = 10_000  # rupees per month for the SIP simulation


# ------------------------------------------------------------------ loading
def short_name(name: str) -> str:
    """'Nippon India Large Cap Fund - Direct Plan Growth ...' -> 'Nippon India Large Cap Fund'"""
    return re.split(r"\s+-\s+", str(name).strip())[0]


def classify(name: str) -> str:
    n = name.lower()
    if "index" in n or "etf" in n:
        return "Index"
    if any(k in n for k in ("money market", "liquid", "overnight", "debt", "bond", "gilt",
                            "banking & psu", "short duration", "ultra short", "corporate")):
        return "Debt"
    return "Equity"


def _parse_dates(col: pd.Series) -> pd.Series:
    d = pd.to_datetime(col, format="%d-%m-%Y", errors="coerce")
    if d.isna().mean() > 0.5:  # fall back to ISO dates
        d = pd.to_datetime(col, errors="coerce")
    return d


def load_real_navs() -> pd.DataFrame:
    """Long table: date, nav, amfi_code, scheme_name, fund, category. Growth plans only."""
    frames = [pd.read_csv(RAW / f, usecols=["date", "nav", "amfi_code", "scheme_name"])
              for f in NAV_FILES if (RAW / f).exists()]
    if not frames:
        raise FileNotFoundError("No real NAV files in data/raw. Run scripts/live_nav_fetch.py first.")
    df = pd.concat(frames, ignore_index=True)
    df["date"] = _parse_dates(df["date"])
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df = df.dropna(subset=["date", "nav"])
    df = df[df["nav"] > 0].drop_duplicates(["amfi_code", "date"])
    # IDCW / dividend plans: NAV falls when money is paid out, so NAV returns are wrong. Exclude.
    df = df[~df["scheme_name"].str.upper().str.contains("IDCW|DIVIDEND|PAYOUT|BONUS", regex=True)]
    df["fund"] = df["scheme_name"].map(short_name)
    df["category"] = df["fund"].map(classify)
    return df.sort_values(["amfi_code", "date"]).reset_index(drop=True)


def adjust_unit_changes(df: pd.DataFrame):
    """Back-adjust NAV breaks caused by face-value / unit changes (not real returns).

    A one-day NAV move of 5x or more (or -80% or worse) cannot be a market return for these
    funds. The ratio is rounded to the nearest power of 10 and earlier NAVs are rescaled so the
    series is continuous. Returns (adjusted_df, log_df); every adjustment is logged.
    """
    log, out = [], []
    for code, g in df.groupby("amfi_code"):
        g = g.sort_values("date").copy()
        ratio = g["nav"] / g["nav"].shift(1)
        for i in np.where((ratio >= 5) | (ratio <= 0.2))[0]:
            factor = 10 ** round(np.log10(ratio.iloc[i]))
            if factor == 1:
                continue
            g.loc[g.index[:i], "nav"] *= factor
            log.append(dict(amfi_code=code, fund=g["fund"].iloc[0], date=g["date"].iloc[i].date(),
                            nav_before=round(g["nav"].iloc[i - 1] / factor, 4), nav_after=round(g["nav"].iloc[i], 4),
                            factor_applied_to_earlier_navs=factor))
        out.append(g)
    return pd.concat(out).reset_index(drop=True), pd.DataFrame(log)


def series_by_code(df: pd.DataFrame) -> dict:
    return {c: g.set_index("date")["nav"] for c, g in df.groupby("amfi_code")}


# ------------------------------------------------------------------ metrics
def _start_for(s: pd.Series, years):
    """Index label of the NAV on/before (end - years). None if history is too short."""
    if years is None:
        return s.index[0]
    t = s.index[-1] - pd.DateOffset(years=years)
    if t < s.index[0]:
        return None
    return s.index[s.index.searchsorted(t, side="right") - 1]


def cagr(s: pd.Series, years=None) -> float:
    start = _start_for(s, years)
    if start is None:
        return np.nan
    days = (s.index[-1] - start).days
    return (s.iloc[-1] / s.loc[start]) ** (365.25 / days) - 1 if days > 0 else np.nan


def risk_metrics(r: pd.Series) -> dict:
    rf_d = RF / TD
    vol = r.std() * np.sqrt(TD)
    downside = np.sqrt((np.minimum(r - rf_d, 0) ** 2).mean()) * np.sqrt(TD)
    ex = (r.mean() - rf_d) * TD
    var95 = np.percentile(r, 5)
    return dict(ann_vol=vol, sharpe=ex / vol if vol else np.nan,
                sortino=ex / downside if downside else np.nan,
                var95_daily=var95, cvar95_daily=r[r <= var95].mean(),
                skew=stats.skew(r), ex_kurtosis=stats.kurtosis(r))


def max_drawdown(s: pd.Series) -> float:
    return (s / s.cummax() - 1).min()


def rolling_cagr(s: pd.Series, years: int) -> pd.Series:
    idx = s.index
    start_t = idx - pd.DateOffset(years=years)
    valid = start_t >= idx[0]
    pos = np.clip(idx.searchsorted(start_t, side="right") - 1, 0, None)
    days = (idx.values - idx.values[pos]).astype("timedelta64[D]").astype(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = (s.values / s.values[pos]) ** (365.25 / days) - 1
    return pd.Series(np.where(valid & (days > 0), out, np.nan), index=idx).dropna()


def xirr(cashflows) -> float:
    t0 = cashflows[0][0]
    f = lambda r: sum(a / (1 + r) ** ((d - t0).days / 365.0) for d, a in cashflows)
    try:
        return optimize.brentq(f, -0.99, 10)
    except ValueError:
        return np.nan


def sip_xirr(s: pd.Series, years: int, amount: float = SIP_AMOUNT) -> dict:
    """Monthly SIP on the first NAV on/after the same calendar day each month."""
    end = s.index[-1]
    start = end - pd.DateOffset(years=years)
    if start < s.index[0]:
        return {}
    flows, units = [], 0.0
    for k in range(12 * years):
        d = start + pd.DateOffset(months=k)
        i = s.index.searchsorted(d, side="left")
        if i >= len(s):
            break
        units += amount / s.iloc[i]
        flows.append((s.index[i], -amount))
    value = units * s.iloc[-1]
    flows.append((end, value))
    invested = amount * (len(flows) - 1)
    return dict(window_years=years, invested=invested, value=value,
                abs_gain_pct=value / invested - 1, sip_xirr=xirr(flows), lumpsum_cagr=cagr(s, years))


def benchmark_stats(r: pd.Series, b: pd.Series) -> dict:
    j = pd.concat([r, b], axis=1, keys=["f", "b"]).dropna()
    if len(j) < 250:
        return {}
    rf_d = RF / TD
    beta = np.cov(j.f, j.b)[0, 1] / j.b.var()
    alpha = ((j.f - rf_d).mean() - beta * (j.b - rf_d).mean()) * TD
    return dict(beta=beta, alpha_ann=alpha, corr_vs_benchmark=j.corr().iloc[0, 1],
                tracking_error=(j.f - j.b).std() * np.sqrt(TD))


def find_benchmark_proxy(df: pd.DataFrame):
    """A plain Nifty 50 index fund (direct, growth) is used as the market proxy when available."""
    nm = df.groupby("amfi_code")["scheme_name"].first().str.lower()
    bad = r"next|mid|small|equal|momentum|value|quality|alpha|vol|arbitrage|100|500|junior"
    hit = nm[nm.str.contains(r"nifty\s*50") & nm.str.contains("index") & ~nm.str.contains(bad)]
    return None if hit.empty else hit.index[0]


# ------------------------------------------------------------------ main
def main():
    df, adj = adjust_unit_changes(load_real_navs())
    adj.to_csv(PROC / "real_nav_adjustments.csv", index=False)
    if len(adj):
        print("Data-quality: unit/face-value breaks back-adjusted:\n", adj.to_string(index=False))
    S = series_by_code(df)
    meta = df.groupby("amfi_code")[["fund", "category", "scheme_name"]].first()
    bench_code = find_benchmark_proxy(df)
    bench_r = S[bench_code].pct_change().dropna() if bench_code else None

    score, sips, roll, years_tbl = [], [], [], {}
    rets = {}
    for code, s in S.items():
        r = s.pct_change().dropna()
        rets[meta.loc[code, "fund"]] = r
        row = dict(amfi_code=code, fund=meta.loc[code, "fund"], category=meta.loc[code, "category"],
                   history_start=s.index[0].date(), last_date=s.index[-1].date(), nav_rows=len(s),
                   cagr_1y=cagr(s, 1), cagr_3y=cagr(s, 3), cagr_5y=cagr(s, 5), cagr_10y=cagr(s, 10),
                   cagr_since_start=cagr(s), max_drawdown=max_drawdown(s), **risk_metrics(r))
        if bench_r is not None and code != bench_code:
            row.update(benchmark_stats(r, bench_r))
        row["benchmark_proxy"] = meta.loc[bench_code, "fund"] if bench_code and code != bench_code else ""
        score.append(row)
        for y in (3, 5, 10):
            d = sip_xirr(s, y)
            if d:
                sips.append(dict(fund=meta.loc[code, "fund"], **d))
        r3 = rolling_cagr(s, 3)
        if len(r3):
            roll.append(dict(fund=meta.loc[code, "fund"], windows=len(r3), rolling_3y_min=r3.min(),
                             rolling_3y_median=r3.median(), rolling_3y_max=r3.max(),
                             pct_windows_below_rf=(r3 < RF).mean(), pct_windows_negative=(r3 < 0).mean()))
        years_tbl[meta.loc[code, "fund"]] = s.groupby(s.index.year).last().pct_change().dropna()

    sc = pd.DataFrame(score)
    sc = sc.sort_values(["category", "cagr_3y"], ascending=[True, False])
    sc.round(4).to_csv(PF / "real_funds_scorecard.csv", index=False)
    pd.DataFrame(sips).round(4).to_csv(PROC / "real_sip_xirr.csv", index=False)
    pd.DataFrame(roll).round(4).to_csv(PROC / "real_rolling_returns.csv", index=False)
    pd.DataFrame(rets).dropna().corr().round(3).to_csv(PROC / "real_correlation.csv")
    pd.DataFrame(years_tbl).round(4).rename_axis("year").to_csv(PROC / "real_calendar_year_returns.csv")

    pd.set_option("display.width", 220, "display.max_columns", 30)
    print(f"Real funds analysed: {len(S)} | benchmark proxy: {meta.loc[bench_code, 'fund'] if bench_code else 'none (run fetch_real_funds.py)'}")
    print(sc[["fund", "category", "history_start", "cagr_3y", "cagr_5y", "ann_vol", "sharpe", "max_drawdown"]].round(3).to_string(index=False))
    return sc


if __name__ == "__main__":
    main()
