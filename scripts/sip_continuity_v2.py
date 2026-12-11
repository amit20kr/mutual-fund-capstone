"""
sip_continuity_v2.py - Honest SIP continuity check (replaces the fixed 35-day rule in notebook 05).

Problem with the old rule: notebook 05 flagged 97.8% of its SIP investors as "at risk". A fixed 35-day
cut-off only makes sense when SIPs are paid by a monthly mandate. This script first TESTS that
assumption, then uses each investor's OWN cadence instead of a fixed threshold.

Steps
  1. Regularity test: what share of consecutive SIP gaps fall in a monthly window (25-35 days)?
  2. Per-investor cadence: for investors with >= 3 SIPs, at_risk = days since last SIP > 2 x own median gap.
  3. Report how many investors can be assessed at all.

Outputs: data/processed/sip_continuity_v2.csv, data/processed/sip_continuity_v2_summary.csv
Run:  python scripts/sip_continuity_v2.py
"""
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
PROC = BASE / "data" / "processed"

t = pd.read_csv(PROC / "08_investor_transactions.csv", parse_dates=["transaction_date"])
sip = t[t["transaction_type"].str.upper().str.contains("SIP")].sort_values(["investor_id", "transaction_date"]).copy()
end = t["transaction_date"].max()
sip["gap_days"] = sip.groupby("investor_id")["transaction_date"].diff().dt.days

monthly_share = sip["gap_days"].dropna().between(25, 35).mean()

g = sip.groupby("investor_id").agg(n_sips=("transaction_date", "size"), last_sip=("transaction_date", "max"),
                                   median_gap=("gap_days", "median"))
g["days_since_last"] = (end - g["last_sip"]).dt.days
g["assessable"] = g["n_sips"] >= 3
g["at_risk_own_cadence"] = g["assessable"] & (g["days_since_last"] > 2 * g["median_gap"].clip(lower=30))
g["at_risk_fixed_35d"] = g["days_since_last"] > 35
g.to_csv(PROC / "sip_continuity_v2.csv")

a = g[g["assessable"]]
summary = pd.DataFrame([
    ("sip_investors", len(g)),
    ("share_of_sip_gaps_in_monthly_window_25_35d", round(monthly_share, 4)),
    ("median_gap_days", float(sip["gap_days"].median())),
    ("fixed_35d_rule_at_risk_share_all_sip_investors", round(g["at_risk_fixed_35d"].mean(), 4)),
    ("investors_with_3plus_sips_assessable", len(a)),
    ("new_rule_at_risk_share_among_assessable", round(a["at_risk_own_cadence"].mean(), 4)),
], columns=["metric", "value"])
summary.to_csv(PROC / "sip_continuity_v2_summary.csv", index=False)
print(summary.to_string(index=False))
print(f"\nInterpretation: only {monthly_share:.0%} of SIP gaps look monthly, so the transaction table does not "
      "behave like real SIP mandates. Treat any continuity or churn number from it as a method demo.")
