"""
fetch_real_funds.py - Add MORE real funds, plus a Nifty 50 index fund as a benchmark proxy.

Run once, with internet, from the project root:
    python scripts/fetch_real_funds.py
    python scripts/real_fund_lab.py
    python scripts/advanced_simulations.py

Why name-matching instead of hard-coded codes: an earlier version of this project used AMFI codes
that belonged to different funds than their labels. Here every code is chosen by searching
mfapi.in, matching on the scheme NAME, and then verified (Direct + Growth plan, recent NAV, long
history). The chosen codes are written to data/raw/real_funds_catalog.csv as an audit trail.

Output: data/raw/real_funds_nav.csv (date dd-mm-yyyy, nav, amfi_code, fund_house, scheme_name)
"""
import re
import time
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import requests

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"
API = "https://api.mfapi.in/mf"
MIN_ROWS, MAX_STALE_DAYS = 1500, 10
ALWAYS = ["direct", "growth"]
EXCLUDE = ["idcw", "dividend", "payout", "bonus", "regular", "etf", "fund of fund", "fof", "segregated",
           "reinvest", "weekly", "monthly", "quarterly", "annual", "next 50", "equal weight", "momentum",
           "quality", "alpha", "low vol", "value", "arbitrage", "tri"]

# (what we want, [(search text, [name must contain all], [name must not contain any]), ...] tried in order)
TARGETS = [
    ("Nifty 50 index fund (benchmark proxy)", [
        ("UTI Nifty 50 Index", ["uti", "nifty 50 index"], []),
        ("HDFC Index Fund Nifty 50", ["hdfc", "index", "nifty 50"], []),
        ("ICICI Prudential Nifty 50 Index", ["icici", "nifty 50 index"], [])]),
    ("Parag Parikh Flexi Cap", [("Parag Parikh Flexi Cap", ["parag parikh", "flexi cap"], [])]),
    ("HDFC Flexi Cap", [("HDFC Flexi Cap", ["hdfc", "flexi cap"], [])]),
    ("Mirae Asset Large Cap", [("Mirae Asset Large Cap", ["mirae", "large cap"], ["mid", "emerging"]),
                               ("Mirae Asset Bluechip", ["mirae", "bluechip"], ["mid"])]),
    ("ICICI Prudential Large Cap", [("ICICI Prudential Large Cap", ["icici", "large cap"], ["mid"]),
                                    ("ICICI Prudential Bluechip", ["icici", "bluechip"], [])]),
    ("Axis Midcap", [("Axis Midcap", ["axis", "midcap"], [])]),
    ("Kotak Midcap", [("Kotak Midcap", ["kotak", "midcap"], []),
                      ("Kotak Emerging Equity", ["kotak", "emerging equity"], [])]),
    ("Nippon India Small Cap", [("Nippon India Small Cap", ["nippon", "small cap"], [])]),
    ("HDFC Corporate Bond", [("HDFC Corporate Bond", ["hdfc", "corporate bond"], [])]),
]


def get_json(url, retries=3):
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, timeout=15)
            r.raise_for_status()
            return r.json()
        except Exception as e:  # network or JSON problems
            print(f"    [attempt {attempt}/{retries} failed] {e}")
            time.sleep(2)
    return None


def has(text, term):
    """Whole-word match, so 'tri' does not hit 'Industries' and 'mid' does not hit 'Midcap'."""
    return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text) is not None


def candidates(query, must, bad):
    res = get_json(f"{API}/search?q={requests.utils.quote(query)}") or []
    out = []
    for item in res:
        name = str(item.get("schemeName", ""))
        low = name.lower()
        if all(has(low, t) for t in ALWAYS + must) and not any(has(low, x) for x in EXCLUDE + bad):
            out.append((len(name), int(item["schemeCode"]), name))
    return [(c, n) for _, c, n in sorted(out)][:3]  # shortest names first


def fetch_history(code):
    payload = get_json(f"{API}/{code}")
    if not payload or not payload.get("data"):
        return None
    meta = payload.get("meta", {})
    df = pd.DataFrame(payload["data"])
    df["amfi_code"] = code
    df["fund_house"] = meta.get("fund_house", "")
    df["scheme_name"] = meta.get("scheme_name", "")
    return df[["date", "nav", "amfi_code", "fund_house", "scheme_name"]]


def valid(df):
    d = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce").dropna()
    return len(d) >= MIN_ROWS and d.max() >= datetime.now() - timedelta(days=MAX_STALE_DAYS)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    frames, catalog = [], []
    for label, alternatives in TARGETS:
        print(f"\n== {label}")
        done = False
        for query, must, bad in alternatives:
            for code, name in candidates(query, must, bad):
                print(f"  trying {code}: {name}")
                df = fetch_history(code)
                time.sleep(1)  # be polite to the free API
                if df is not None and valid(df):
                    d = pd.to_datetime(df["date"], format="%d-%m-%Y")
                    print(f"  OK  {len(df)} rows, {d.min().date()} to {d.max().date()}")
                    frames.append(df)
                    catalog.append(dict(target=label, amfi_code=code, scheme_name=df["scheme_name"].iloc[0],
                                        rows=len(df), first_date=d.min().date(), last_date=d.max().date()))
                    done = True
                    break
            if done:
                break
        if not done:
            print("  [skipped] no matching, active, long-history scheme found")
    if not frames:
        print("\n[ERROR] nothing fetched (no internet or API change).")
        return
    pd.concat(frames, ignore_index=True).to_csv(RAW / "real_funds_nav.csv", index=False)
    pd.DataFrame(catalog).to_csv(RAW / "real_funds_catalog.csv", index=False)
    print(f"\n[SUCCESS] {len(frames)} funds saved to data/raw/real_funds_nav.csv (audit trail: real_funds_catalog.csv)")


if __name__ == "__main__":
    main()
