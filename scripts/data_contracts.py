"""Contracts shared by the offline capstone workflows."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SIP_REFERENCE = ROOT / "data/reference/amfi_sip_contributions_2026-12-11.csv"
SIP_MONTHS = pd.period_range("2022-01", "2025-12", freq="M").astype(str)
SIP_TOLERANCE_CRORE = 0


def reconcile_sip(csv_path, reference_path=SIP_REFERENCE):
    actual = pd.read_csv(csv_path, usecols=["month", "sip_inflow_crore"])
    reference = pd.read_csv(reference_path)
    for frame in (actual, reference):
        if len(frame) != len(SIP_MONTHS) or set(frame["month"]) != set(SIP_MONTHS):
            raise ValueError("SIP inputs must have exactly one row per month, 2022-01 through 2025-12")
    if (reference["source_url"] != "https://www.amfiindia.com/mutual-fund").any():
        raise ValueError("Unexpected AMFI SIP reference source")
    if pd.to_datetime(reference["retrieved_on"], format="%Y-%m-%d").isna().any():
        raise ValueError("Each AMFI SIP reference row requires a retrieval date")
    joined = actual.merge(reference, on="month", validate="one_to_one")
    joined["difference_crore"] = joined["sip_inflow_crore"] - joined["crore"]
    if not np.isfinite(joined["difference_crore"]).all():
        raise ValueError("SIP contribution must be finite for every month")
    return joined.sort_values("month")


def annualized_return(series, years=None):
    """Use the last available NAV on or before the calendar anniversary."""
    if series.empty:
        return np.nan
    end = series.index[-1]
    start = series.index[0]
    if years is not None:
        cutoff = end - pd.DateOffset(years=years)
        if cutoff < start:
            return np.nan
        start = series.index[series.index.searchsorted(cutoff, side="right") - 1]
    days = (end - start).days
    return (series.iloc[-1] / series.loc[start]) ** (365.25 / days) - 1 if days > 0 else np.nan


def write_csv(frame, destination, **options):
    """Publish a completed CSV without truncating the previous file."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, delete=False) as tmp:
        staged = Path(tmp.name)
    try:
        frame.to_csv(staged, index=False, **options)
        os.replace(staged, destination)
    finally:
        staged.unlink(missing_ok=True)
