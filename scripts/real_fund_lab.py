"""Offline analytics for the verified direct-growth NAV snapshot."""

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from data_contracts import ROOT, annualized_return, write_csv
from fetch_real_funds import SNAPSHOT, read_universe

BASE = ROOT
RAW, PROC, PF = BASE / "data/raw", BASE / "data/processed", BASE / "fund_performance"
RF, TD, SIP_AMOUNT = 0.065, 252, 10_000


def load_real_navs(path=SNAPSHOT):
    data = pd.read_csv(path)
    schemes = read_universe()
    if set(data["amfi_code"]) != set(schemes["amfi_code"]):
        raise ValueError("NAV snapshot does not cover the approved universe")
    data["date"] = pd.to_datetime(data["date"], format="%Y-%m-%d")
    data["nav"] = pd.to_numeric(data["nav"])
    if (data["date"].isna().any() or data.duplicated(["amfi_code", "date"]).any()
            or not np.isfinite(data["nav"]).all() or data["nav"].le(0).any()):
        raise ValueError("NAV snapshot contains an invalid or duplicate observation")
    retrieved = pd.to_datetime(data["retrieved_on"], format="%Y-%m-%d")
    if retrieved.isna().any() or retrieved.nunique() != 1 or data["date"].gt(retrieved).any():
        raise ValueError("NAV snapshot must have one valid retrieval date at or after its observations")
    data = data.merge(schemes, on="amfi_code", validate="many_to_one")
    data["fund"] = data["scheme_name"].str.replace(r"\s+-\s+Direct Plan\b.*$", "", case=False, regex=True)
    return data.sort_values(["amfi_code", "date"]).reset_index(drop=True)


def adjust_unit_changes(data):
    """Quarantine the prefix through an unexplained break; keep the intact latest segment."""
    frames, issues = [], []
    for code, group in data.groupby("amfi_code"):
        group = group.sort_values("date")
        ratio = group["nav"] / group["nav"].shift()
        breaks = ratio[ratio.ge(5) | ratio.le(0.2)]
        if not breaks.empty:
            cutoff = group.loc[breaks.index[-1], "date"]
            for index, size in breaks.items():
                issues.append({"amfi_code": code, "break_date": group.loc[index, "date"].date(),
                               "nav_ratio": size, "kept_from": cutoff.date(),
                               "action": "Earlier observations quarantined"})
            group = group.loc[group["date"].ge(cutoff)]
        frames.append(group)
    columns = ["amfi_code", "break_date", "nav_ratio", "kept_from", "action"]
    return pd.concat(frames, ignore_index=True), pd.DataFrame(issues, columns=columns)


def series_by_code(data):
    return {code: group.set_index("date")["nav"] for code, group in data.groupby("amfi_code")}


def find_benchmark_proxy(data):
    return int(data.loc[data["is_benchmark"].eq(1), "amfi_code"].iloc[0])


def xirr(dates, flows):
    elapsed = (dates - dates[0]).days.to_numpy() / 365
    try:
        return brentq(lambda r: np.dot(flows, np.power(1 + r, -elapsed)), -0.99, 10)
    except ValueError:
        return np.nan


def sip_xirr(series, years):
    end = series.index[-1]
    nominal_start = end - pd.DateOffset(years=years)
    if nominal_start < series.index[0]:
        return np.nan
    first = pd.DatetimeIndex([nominal_start + pd.DateOffset(months=i) for i in range(years * 12)])
    payment_dates = series.index[series.index.searchsorted(first, side="left")]
    if not payment_dates.is_unique or payment_dates[-1] >= end:
        return np.nan
    terminal = (SIP_AMOUNT / series.loc[payment_dates]).sum() * series.iloc[-1]
    amounts = np.r_[np.full(len(payment_dates), -SIP_AMOUNT), terminal]
    return xirr(payment_dates.append(pd.DatetimeIndex([end])), amounts)


def window_tables(data):
    """Use one shared calendar for the 16 active funds and the benchmark."""
    eligible = data.loc[data["category"].ne("Index") | data["is_benchmark"].eq(1)]
    prices = eligible.pivot(index="date", columns="amfi_code", values="nav").dropna()
    if prices.empty:
        raise ValueError("No common NAV dates across the research cohort")
    benchmark = find_benchmark_proxy(eligible)
    peers = data.loc[data["category"].eq("Index") & data["is_benchmark"].eq(0)]
    peer_prices = peers.pivot(index="date", columns="amfi_code", values="nav")
    # Use completed months only, avoiding a shorter final month in the distribution.
    complete = prices.loc[prices.index.to_period("M") < prices.index[-1].to_period("M")]
    ends = complete.groupby(complete.index.to_period("M")).tail(1).index
    active_rows, sip_rows = [], []
    for end in ends:
        history = prices.loc[:end]
        cutoff = end - pd.DateOffset(years=3)
        if cutoff >= history.index[0]:
            start = history.index[history.index.searchsorted(cutoff, side="right") - 1]
            if (cutoff - start).days <= 7:
                cagr = (history.loc[end] / history.loc[start]) ** (365.25 / (end - start).days) - 1
                # Exact same start/end observations, with no interpolation or look-ahead.
                matched = peer_prices.reindex([start, end]).dropna(axis=1)
                peer_cagr = (matched.iloc[1] / matched.iloc[0]) ** (365.25 / (end - start).days) - 1
                peer_count = len(peer_cagr)
                # Symmetric envelope around UTI; unavailable until all four peers have coverage.
                band = (peer_cagr - cagr[benchmark]).abs().max() if peer_count == 4 else np.nan
                for code, value in cagr.drop(index=benchmark).items():
                    active_rows.append((code, start.date(), end.date(), value, cagr[benchmark],
                                        value - cagr[benchmark], peer_count, band))
        for years in (3, 10):
            if end - pd.DateOffset(years=years) < history.index[0]:
                continue
            for code in history:
                value = sip_xirr(history[code], years)
                if np.isfinite(value):
                    sip_rows.append((code, end.date(), years, value))
    active = pd.DataFrame(active_rows, columns=[
        "amfi_code", "window_start", "window_end", "fund_cagr", "benchmark_cagr", "excess_cagr",
        "tracking_peer_count", "tracking_band",
    ])
    sip = pd.DataFrame(sip_rows, columns=["amfi_code", "window_end", "years", "sip_xirr"])
    return active, sip


def scorecard(data):
    series = series_by_code(data)
    proxy = find_benchmark_proxy(data)
    common_end = min(history.index[-1] for history in series.values())
    rows = []
    for code, history in series.items():
        shared = pd.concat([history, series[proxy]], axis=1, keys=["fund", "proxy"]).dropna().loc[:common_end]
        if len(shared) < 2:
            continue
        returns = shared.pct_change().dropna()
        daily = returns["fund"]
        volatility = daily.std() * np.sqrt(TD)
        beta = daily.cov(returns["proxy"]) / returns["proxy"].var() if code != proxy and returns["proxy"].var() else np.nan
        alpha = ((daily.mean() - RF / TD) - beta * (returns["proxy"].mean() - RF / TD)) * TD
        s = shared["fund"]
        rows.append({
            "amfi_code": code, "history_start": s.index[0].date(), "last_date": s.index[-1].date(),
            "nav_rows_on_shared_dates": len(s),
            **{f"cagr_{years}y": annualized_return(s, years) for years in (1, 3, 5, 10)},
            "sharpe": (daily.mean() * TD - RF) / volatility if volatility > 0 else np.nan,
            "ann_vol": volatility, "max_drawdown": (s / s.cummax() - 1).min(),
            "beta_vs_proxy": beta, "alpha_ann_vs_proxy": alpha,
        })
    meta = data[["amfi_code", "fund", "category", "is_benchmark"]].drop_duplicates()
    return meta.merge(pd.DataFrame(rows), on="amfi_code", validate="one_to_one").sort_values(["category", "amfi_code"])


def write_code_audit(data):
    """Record synthetic collisions without importing the sandbox identities into REAL tables."""
    sandbox = pd.read_csv(PROC / "01_fund_master.csv", usecols=["amfi_code", "scheme_name"])
    legacy = pd.read_csv(RAW / "live_fetched_all_schemes.csv", usecols=["amfi_code", "scheme_name"])
    legacy = legacy.drop_duplicates("amfi_code").rename(columns={"scheme_name": "legacy_provider_name"})
    real = data[["amfi_code", "scheme_name", "isin_growth"]].drop_duplicates()
    audit = legacy.merge(real, on="amfi_code", how="outer", validate="one_to_one")
    audit = audit.merge(sandbox.rename(columns={"scheme_name": "sandbox_name"}), on="amfi_code",
                        how="left", validate="one_to_one")
    audit["used_in_real_snapshot"] = audit["scheme_name"].notna()
    audit["identity_rule"] = "REAL uses verified provider code and growth ISIN. Sandbox labels stay isolated."
    write_csv(audit.sort_values("amfi_code"), PROC / "fund_code_audit.csv")


def main():
    data, breaks = adjust_unit_changes(load_real_navs())
    results = scorecard(data)
    write_csv(results.round(6), PF / "real_funds_scorecard.csv")
    write_csv(breaks, PROC / "real_nav_adjustments.csv")
    write_code_audit(data)
    print(f"{len(results)} real direct-growth schemes, {len(data):,} usable NAVs, {len(breaks)} quarantined breaks.")
    return results


if __name__ == "__main__":
    main()
