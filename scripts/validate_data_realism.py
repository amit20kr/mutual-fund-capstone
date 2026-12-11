"""
validate_data_realism.py - Tests how close the project data is to real Indian mutual fund data.

Compares the project's NAV / benchmark / industry tables against:
  (a) real NAVs downloaded from mfapi.in (data/raw/live_fetched_all_schemes.csv), and
  (b) published AMFI / NSE figures hard-coded below as anchors.

Outputs:
  reports/Data_Realism_Report.md        - PASS/FAIL table + provenance verdict
  data/processed/fund_code_audit.csv    - master name vs real name for each live-fetched AMFI code
  (real-fund metrics now come from scripts/real_fund_lab.py)
Run:  python scripts/validate_data_realism.py
"""
import numpy as np
import pandas as pd
from pathlib import Path
from scipy import stats

BASE = Path(__file__).resolve().parent.parent
P, RAW = BASE / "data" / "processed", BASE / "data" / "raw"
RF = 0.065

# ---- External anchors (published figures) ----
AMFI_SIP = {"2022-04": 11863, "2022-05": 12286, "2022-06": 12276, "2022-07": 12140,
            "2024-10": 25323, "2024-11": 25320, "2024-12": 26459, "2025-05": 26688, "2025-12": 31002}
AMC_AUM_DEC25 = {"SBI Mutual Fund": 12.49, "ICICI Prudential MF": 10.76, "HDFC Mutual Fund": 9.25,
                 "Nippon India MF": 7.00, "Kotak Mahindra MF": 5.73}  # AMFI avg AUM, Rs lakh crore
NIFTY50_29MAY2026 = 23547.75
EVENTS = {"2024-06-04": "Election-result crash", "2025-04-07": "US tariff selloff", "2022-06-13": "Jun-2022 selloff"}

fm = pd.read_csv(P / "01_fund_master.csv")
nav = pd.read_csv(P / "02_nav_history.csv", parse_dates=["date"]).sort_values(["amfi_code", "date"])
nav["r"] = nav.groupby("amfi_code")["nav"].pct_change()
bench = pd.read_csv(P / "10_benchmark_indices.csv", parse_dates=["date"])
bw = bench.pivot(index="date", columns="index_name", values="close_value")
live = pd.read_csv(RAW / "live_fetched_all_schemes.csv")
live["date"] = pd.to_datetime(live["date"], dayfirst=True)
live["nav"] = live["nav"].astype(float)
live = live.sort_values(["amfi_code", "date"])
rows = []


def add(check, result, ok, why):
    rows.append((check, result, "PASS" if ok else "FAIL", why))


# 1. AMFI code audit
audit = (live.groupby("amfi_code")["scheme_name"].first().rename("real_scheme_name").reset_index()
         .merge(fm[["amfi_code", "scheme_name"]].rename(columns={"scheme_name": "master_scheme_name"}), on="amfi_code", how="left"))
audit["names_match"] = audit.apply(lambda x: " ".join(str(x.master_scheme_name).lower().split()[:3]) == " ".join(x.real_scheme_name.lower().split()[:3]), axis=1)
audit.to_csv(P / "fund_code_audit.csv", index=False)
add("AMFI codes point to the named fund", f"{int(audit.names_match.sum())}/{len(audit)} verified codes match", audit.names_match.all(),
    "Codes in 01_fund_master.csv were not taken from AMFI for most funds")

# 2. Calendar
real_eq = live[live.amfi_code == 118632].set_index("date")["nav"]
syn_dates = nav[nav.amfi_code == nav.amfi_code.iloc[0]]["date"]
in_window = syn_dates[(syn_dates >= real_eq.index.min()) & (syn_dates <= real_eq.index.max())]
no_real = (~in_window.isin(real_eq.index)).mean()
add("NAV dates respect market holidays", f"{no_real:.1%} of synthetic dates have no real NAV", no_real < 0.01,
    "Synthetic series has a NAV on every weekday; real funds skip ~15 holidays/yr")

# 3. Return shape
eq = fm[fm.category == "Equity"].amfi_code
syn_r = nav[nav.amfi_code.isin(eq)].groupby("amfi_code")["r"].apply(lambda s: pd.Series({"sk": stats.skew(s.dropna()), "ku": stats.kurtosis(s.dropna())})).unstack()
real_ids = [118632, 120503, 120841, 125497]
real_r = {c: live[live.amfi_code == c].set_index("date")["nav"].loc["2022-01-03":].pct_change().dropna() for c in real_ids}
rs, rk = np.mean([stats.skew(v) for v in real_r.values()]), np.mean([stats.kurtosis(v) for v in real_r.values()])
add("Return skew and fat tails", f"synthetic skew {syn_r.sk.mean():+.2f}, ex-kurt {syn_r.ku.mean():+.2f} ; real skew {rs:+.2f}, ex-kurt {rk:+.2f}",
    abs(syn_r.ku.mean() - rk) < 1.5, "Real equity funds are negatively skewed with fat tails; synthetic returns are near-Gaussian")

# 4. Benchmark linkage
res = []
for c, g in nav.groupby("amfi_code"):
    b = fm.set_index("amfi_code").benchmark[c]
    j = pd.concat([g.set_index("date")["r"], bw[b].pct_change()], axis=1, keys=["f", "b"]).dropna()
    res.append(j.corr().iloc[0, 1])
add("Fund vs own benchmark correlation", f"mean {np.mean(res):+.3f}", np.mean(res) > 0.7, "Real diversified equity funds correlate 0.85-0.98 with their benchmark")
bb = bw.pct_change().corr()
add("Index vs index correlation (NIFTY50 vs NIFTY500)", f"{bb.loc['NIFTY50', 'NIFTY500']:+.3f}", bb.loc["NIFTY50", "NIFTY500"] > 0.9, "These indices overlap heavily in reality")
w = nav[nav.amfi_code.isin(eq)].pivot(index="date", columns="amfi_code", values="r").corr().values
add("Equity fund vs equity fund correlation", f"mean {w[np.triu_indices(len(w), 1)].mean():+.3f}", w[np.triu_indices(len(w), 1)].mean() > 0.6, "Real equity funds move together")
pairs = []
fm["stem"] = fm.scheme_name.str.split(" - ").str[0]
for stem, g in fm[fm.category == "Equity"].groupby("stem"):
    if set(g.plan) >= {"Regular", "Direct"}:
        j = nav[nav.amfi_code.isin(g.amfi_code)].pivot(index="date", columns="amfi_code", values="r").dropna()
        pairs.append(j.corr().iloc[0, 1])
add("Regular vs Direct plan of same fund", f"mean corr {np.mean(pairs):+.3f} over {len(pairs)} pairs", np.mean(pairs) > 0.99, "Same portfolio: correlation should be ~1.00")

# 5. Benchmark level and event days
last = bw["NIFTY50"].dropna().iloc[-1]
add("NIFTY50 level on 29-May-2026", f"{last:,.0f} vs actual {NIFTY50_29MAY2026:,.0f} ({last / NIFTY50_29MAY2026 - 1:+.0%})", abs(last / NIFTY50_29MAY2026 - 1) < 0.02, "Index series drifts away from actual level")
eqr = nav[nav.amfi_code.isin(eq)].groupby("date")["r"].mean()
txt = []
for d, lab in EVENTS.items():
    txt.append(f"{lab}: syn {eqr.get(pd.Timestamp(d), np.nan):+.2%} vs real {real_r[118632].get(pd.Timestamp(d), np.nan):+.2%}")
add("Known market-event days", "; ".join(txt), False, "Synthetic equity funds do not react to real crashes")

# 6. Industry tables vs AMFI
sip = pd.read_csv(P / "04_monthly_sip_inflows.csv")
sip["m"] = pd.to_datetime(sip["month"]).dt.strftime("%Y-%m")
d = max(abs(sip.set_index("m").sip_inflow_crore.get(k) - v) for k, v in AMFI_SIP.items())
add("Industry SIP inflows vs AMFI", f"max gap {d:,.0f} Cr across {len(AMFI_SIP)} months", d <= 10, "Table 04 reproduces published AMFI figures")
aum = pd.read_csv(P / "03_aum_by_fund_house.csv", parse_dates=["date"])
a = aum[aum.date == aum.date.max()].set_index("fund_house").aum_lakh_crore
gap = max(abs(a.get(k) / v - 1) for k, v in AMC_AUM_DEC25.items())
add("Fund-house AUM (Dec 2025) vs AMFI", f"max gap {gap:.1%} for top 5 AMCs", gap < 0.03, "Table 03 is close to published AMFI averages")

# (Real-fund scorecard is produced by scripts/real_fund_lab.py, which also back-adjusts NAV unit changes.)

# ---- Report ----
fails = sum(1 for r in rows if r[2] == "FAIL")
md = ["# Data Realism Report", "", f"Auto-generated by `scripts/validate_data_realism.py`. {len(rows) - fails} PASS / {fails} FAIL.", "",
      "| Check | Result | Verdict | Why it matters |", "|---|---|---|---|"]
md += [f"| {a} | {b} | **{c}** | {d} |" for a, b, c, d in rows]
md += ["", "## Provenance verdict", "",
       "| Dataset | Status |", "|---|---|",
       "| 03 AUM by fund house, 04 SIP inflows (and likely 05, 06) | Real / AMFI-anchored |",
       "| 02 NAV history (40 funds) | Synthetic |", "| 10 Benchmark indices | Synthetic |",
       "| 08 Investor transactions | Synthetic (5,000 simulated investors) |", "| 07 Scheme performance, 09 Holdings | Not independently verifiable |",
       "| `live_fetched_*.csv` | Real (mfapi.in), but several codes belong to different funds than their labels |", ""]
(BASE / "reports" / "Data_Realism_Report.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
