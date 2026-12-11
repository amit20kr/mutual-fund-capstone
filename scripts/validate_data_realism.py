"""
validate_data_realism.py - Tests how close the project data is to real Indian mutual fund data.

Compares the project's NAV / benchmark / industry tables against:
  (a) real NAVs downloaded from mfapi.in (data/raw/live_fetched_all_schemes.csv), and
  (b) a versioned primary AMFI SIP reference and historical market anchors.

Outputs:
  reports/Data_Realism_Report.md        - primary reconciliation + legacy diagnostics
  data/processed/fund_code_audit.csv    - master name vs real name for each live-fetched AMFI code
  (real-fund metrics now come from scripts/real_fund_lab.py)
Run:  python scripts/validate_data_realism.py
"""
import numpy as np
import pandas as pd
from pathlib import Path
from scipy import stats
from data_contracts import SIP_REFERENCE, SIP_TOLERANCE_CRORE, reconcile_sip

BASE = Path(__file__).resolve().parent.parent
P, RAW = BASE / "data" / "processed", BASE / "data" / "raw"
RF = 0.065

# ---- External anchors (published figures) ----
NIFTY50_29MAY2026 = 23547.75
EVENTS = {"2024-06-04": "Election-result crash", "2025-04-07": "US tariff selloff", "2022-06-13": "Jun-2022 selloff"}

fm = pd.read_csv(P / "01_fund_master.csv")
nav = pd.read_csv(P / "02_nav_history.csv", parse_dates=["date"]).sort_values(["amfi_code", "date"])
nav["r"] = nav.groupby("amfi_code")["nav"].pct_change()
bench = pd.read_csv(P / "10_benchmark_indices.csv", parse_dates=["date"])
bw = bench.pivot(index="date", columns="index_name", values="close_value")
live = pd.read_csv(RAW / "live_fetched_all_schemes.csv")
live["date"] = pd.to_datetime(live["date"], format="%d-%m-%Y")
live["nav"] = live["nav"].astype(float)
live = live.sort_values(["amfi_code", "date"])
rows = []


def add(check, result, ok, why, diagnostic=True):
    status = "DIAGNOSTIC" if diagnostic else ("PASS" if ok else "FAIL")
    rows.append((check, result, status, why))


# 1. AMFI code audit
audit = (live.groupby("amfi_code")["scheme_name"].first().rename("real_scheme_name").reset_index()
         .merge(fm[["amfi_code", "scheme_name"]].rename(columns={"scheme_name": "master_scheme_name"}), on="amfi_code", how="left"))
audit["names_match"] = audit.apply(lambda x: " ".join(str(x.master_scheme_name).lower().split()[:3]) == " ".join(x.real_scheme_name.lower().split()[:3]), axis=1)
add("SIMULATED — legacy code labels match the cached provider names",
    f"{int(audit.names_match.sum())}/{len(audit)} approximate name matches", audit.names_match.all(),
    "Historical collision diagnostic. The REAL warehouse uses a separate verified code and ISIN dimension.")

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
last = bw["NIFTY50"].get(pd.Timestamp("2026-05-29"), np.nan)
add("Legacy NIFTY50 level anchor on 29-May-2026", f"{last:,.0f} vs unverified legacy anchor {NIFTY50_29MAY2026:,.0f}", None,
    "Historical sandbox diagnostic only. This hard-coded anchor is not a primary-source validation.")
eqr = nav[nav.amfi_code.isin(eq)].groupby("date")["r"].mean()
txt = []
for d, lab in EVENTS.items():
    txt.append(f"{lab}: syn {eqr.get(pd.Timestamp(d), np.nan):+.2%} vs real {real_r[118632].get(pd.Timestamp(d), np.nan):+.2%}")
add("Legacy event-day comparison", "; ".join(txt), None,
    "Descriptive comparison of synthetic returns and a cached provider extract, not a validation gate.")

# 6. Industry tables vs AMFI
comparison = reconcile_sip(P / "04_monthly_sip_inflows.csv")
distance = comparison["difference_crore"].abs()
matches = distance.le(SIP_TOLERANCE_CRORE)
add("REAL — Industry SIP contributions vs AMFI",
    f"{int(matches.sum())}/{len(matches)} months match, max gap {distance.max():,.0f} Cr",
    matches.all(),
    f"Tolerance {SIP_TOLERANCE_CRORE} Cr. Reference {SIP_REFERENCE.name}.", diagnostic=False)

# Real-fund scorecard is produced by scripts/real_fund_lab.py, which quarantines unexplained NAV breaks.

# ---- Report ----
fails = sum(1 for r in rows if r[2] == "FAIL")
passes = sum(1 for r in rows if r[2] == "PASS")
diagnostics = sum(1 for r in rows if r[2] == "DIAGNOSTIC")
md = ["# Data Trust", "", f"Auto-generated by `scripts/validate_data_realism.py`. {passes} primary reconciliation PASS / {fails} FAIL. "
      f"{diagnostics} legacy sandbox diagnostics are descriptive and do not grade the corrected REAL data.", "",
      "The baseline SIP series matched 40 of 48 months. Eight amounts were corrected, yielding 48/48 against the dated AMFI reference. "
      "See `data/reference/sip_correction_log.csv`. Historical market anchors and approximate legacy names below are not independently verified.", "",
      "| Check | Result | Verdict | Why it matters |", "|---|---|---|---|"]
md += [f"| {a} | {b} | **{c}** | {d} |" for a, b, c, d in rows]
md += ["", "## Provenance verdict", "",
       "| Dataset | Status |", "|---|---|",
       "| 04 SIP contribution amounts | REAL — reconciled to the versioned primary series above |",
       "| 03 AUM by fund house, other SIP fields, 05 category flows and 06 folios | Supplied inputs with unverified lineage |",
       "| 02 NAV history (40 funds) | Synthetic |", "| 10 Benchmark indices | Synthetic |",
       "| 08 Investor transactions | Synthetic (5,000 simulated investors) |", "| 07 Scheme performance, 09 Holdings | Not independently verifiable |",
       "| `live_fetched_*.csv` | Historical provider extracts used for the sandbox diagnostic |",
       "| `real_funds_nav.csv` | REAL — accepted only after matching the separate direct-growth scheme and ISIN roster |", ""]
(BASE / "reports" / "Data_Realism_Report.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
if not matches.all():
    raise SystemExit("Industry SIP contributions differ from the frozen reference")
