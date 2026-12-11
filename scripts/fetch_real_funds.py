"""Refresh the complete approved direct-growth universe from mfapi.in."""

import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests

from data_contracts import ROOT, write_csv

API = "https://api.mfapi.in/mf"
UNIVERSE = ROOT / "data/reference/real_scheme_universe.csv"
SNAPSHOT = ROOT / "data/raw/real_funds_nav.csv"


def read_universe(path=UNIVERSE):
    schemes = pd.read_csv(path)
    if (not schemes["amfi_code"].is_unique or not schemes["isin_growth"].is_unique
            or not schemes["is_benchmark"].isin([0, 1]).all()
            or schemes["is_benchmark"].sum() != 1):
        raise ValueError("The universe must contain unique scheme/ISIN keys and one benchmark")
    benchmark = schemes.loc[schemes["is_benchmark"].eq(1)].iloc[0]
    if benchmark["category"] != "Index" or "nifty 50" not in benchmark["scheme_name"].lower():
        raise ValueError("The benchmark must be a Nifty 50 index plan")
    return schemes


def validate_history(frame, expected, as_of, min_rows=750, max_stale_days=10):
    dates = pd.to_datetime(frame["date"], format="%d-%m-%Y")
    nav = pd.to_numeric(frame["nav"])
    if (len(dates) < min_rows or dates.isna().any() or dates.duplicated().any()
            or not np.isfinite(nav).all() or nav.le(0).any()):
        raise ValueError(f"{expected.amfi_code} has incomplete, duplicate or invalid NAV observations")
    age = (pd.Timestamp(as_of) - dates.max()).days
    if not 0 <= age <= max_stale_days:
        raise ValueError(f"{expected.amfi_code} has a stale or future NAV date")
    return pd.DataFrame({
        "amfi_code": expected.amfi_code,
        "date": dates.dt.strftime("%Y-%m-%d"),
        "nav": nav,
        "retrieved_on": as_of.isoformat(),
    }).sort_values("date")


def request_history(session, expected):
    url = f"{API}/{int(expected.amfi_code)}"
    for attempt in range(3):
        try:
            response = session.get(url, timeout=(5, 18))
            response.raise_for_status()
            return response.json()
        except (requests.RequestException, ValueError):
            if attempt == 2:
                raise
            time.sleep(1 + attempt)


def verify_identity(payload, expected):
    meta = payload["meta"]
    actual = " ".join(meta["scheme_name"].lower().split())
    required = " ".join(expected.scheme_name.lower().split())
    if (int(meta["scheme_code"]) != expected.amfi_code or actual != required
            or meta.get("isin_growth") != expected.isin_growth
            or "direct" not in actual or "growth" not in actual
            or any(term in actual for term in ("idcw", "dividend", "payout"))):
        raise ValueError(f"{expected.amfi_code} did not match the approved direct-growth identity")


def refresh(universe=UNIVERSE, destination=SNAPSHOT):
    schemes = read_universe(universe)
    destination = Path(destination)
    if destination.exists():
        previous = set(pd.read_csv(destination, usecols=["amfi_code"])["amfi_code"])
        if not previous.issubset(schemes["amfi_code"]):
            raise ValueError("The approved universe would remove existing schemes")

    as_of = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    frames = []
    failures = []
    with requests.Session() as session:
        for expected in schemes.itertuples(index=False):
            try:
                payload = request_history(session, expected)
                verify_identity(payload, expected)
                frame = validate_history(pd.DataFrame(payload["data"]), expected, as_of)
                frames.append(frame)
                print(f"{expected.amfi_code}: {len(frame):,} observations through {frame.date.max()}", flush=True)
            except (requests.RequestException, KeyError, TypeError, ValueError) as exc:
                failures.append(f"{expected.amfi_code} ({type(exc).__name__})")
                print(f"{expected.amfi_code}: rejected history", file=sys.stderr, flush=True)
            time.sleep(0.2)
    if failures:
        raise ValueError("Required schemes failed validation: " + ", ".join(failures))
    snapshot = pd.concat(frames, ignore_index=True)
    write_csv(snapshot, destination)
    print(f"Published {len(schemes)} verified codes and {len(snapshot):,} raw NAV observations.")
    return snapshot


def main():
    try:
        refresh()
    except (requests.RequestException, KeyError, TypeError, ValueError, OSError) as exc:
        print(f"DEGRADED: complete NAV refresh failed. Previous snapshot retained. {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
