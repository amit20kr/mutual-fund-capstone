# Mutual Fund Analytics Project: Guide

An end-to-end mutual fund analytics project: Python ETL, star-schema SQLite database, SQL analysis, performance and risk metrics, Power BI and Streamlit dashboards, and a validation layer that checks the data against real sources.

> **Read this first: data provenance.** Fund-level NAVs, benchmark indices and investor transactions in the main database are **simulated**. Industry tables (monthly SIP inflows, fund-house AUM) **match AMFI**. A separate **Real Funds Lab** runs the same kinds of analytics on **real NAVs from mfapi.in**. Every claim in this project states which of the two it rests on. Evidence: `reports/Data_Realism_Report.md`.

---

## Quick links (no code needed)

* **Final report:** `reports/Final_Report.pdf` (source: `reports/Final_Report.md`)
* **Slides:** `reports/Presentation.pptx`
* **Data validation evidence:** `reports/Data_Realism_Report.md`
* **Dashboard screenshots:** `dashboard/screenshots/`
* **Charts:** `reports/charts/` (EDA) and `reports/adv_analytics/` (Monte Carlo, Efficient Frontier)

---

## Deliverables map

| ID | Deliverable | Where |
| :--- | :--- | :--- |
| D1 | ETL pipeline | `scripts/etl_pipeline.py`, `notebooks/01_data_ingestion.ipynb`, `notebooks/02_data_cleaning.ipynb` |
| D2 | SQLite database (star schema) | `data/db/mf_analytics.db`, `sql/schema.sql`, `sql/data_dictionary.md`, `sql/queries.sql` |
| D3 | EDA | `notebooks/03_eda_analysis.ipynb` |
| D4 | Performance metrics | `scripts/compute_metrics.py`, `notebooks/04_performance_analytics.ipynb`, `fund_performance/fund_scorecard.csv` |
| D5 | Interactive dashboard | `dashboard/mf_analytics.pbix` (Power BI), `app.py` (Streamlit, 6 pages) |
| D6 | Advanced analytics | `notebooks/05_advanced_analytics.ipynb`, `scripts/recommender.py`, `scripts/sip_continuity_v2.py` |
| D7 | Report and slides | `reports/Final_Report.pdf`, `reports/Presentation.pptx` |

## Bonus challenges

| ID | Bonus | Where |
| :--- | :--- | :--- |
| B1 | Scheduled pipeline | `scripts/schedule_etl.bat` (runs fetch, ETL, metrics, real-fund analytics, simulations, validation) |
| B2 | Streamlit app | `app.py` |
| B3 | Monte Carlo SIP projection | `scripts/advanced_simulations.py` -> `reports/adv_analytics/06_monte_carlo_nav_projection.png` (on **real** NAVs) |
| B4 | Markowitz Efficient Frontier | `scripts/advanced_simulations.py` -> `reports/adv_analytics/07_markowitz_efficient_frontier.png` (on **real** NAVs) |
| B5 | HTML email report | `scripts/email_report.py` (builds `reports/email_preview.html`; the send step is intentionally disabled) |

---

## Project layers

| Layer | What it does | Data it rests on |
| :--- | :--- | :--- |
| 1. Pipeline and warehouse | Clean 10 datasets, load a star schema, SQL analysis | Provided datasets (mostly simulated) |
| 2. Scoring model | CAGR, Sharpe, Sortino, Alpha/Beta, VaR, weighted fund score | Simulated NAVs: **method demonstration only** |
| 3. Validation | 11 automated realism checks, AMFI code audit | Real AMFI figures and real mfapi.in NAVs |
| 4. Real Funds Lab | Scorecard, SIP XIRR, rolling returns, correlation, Markowitz, Monte Carlo | **Real NAVs** |

## Data provenance

| Data | Status |
| :--- | :--- |
| `03_aum_by_fund_house`, `04_monthly_sip_inflows` | Real: SIP matches AMFI to the crore on 9 checked months; top-5 AMC AUM within 1.2% |
| `05_category_inflows`, `06_industry_folio_count` | Not independently verified |
| `02_nav_history`, `10_benchmark_indices`, `08_investor_transactions` | Simulated: ~0 correlation with real markets, no fat tails, NAV on market holidays |
| `07_scheme_performance`, `09_portfolio_holdings` | Not independently verified |
| `data/raw/live_fetched_*.csv` | Real NAVs from mfapi.in. Five of the six AMFI codes belong to different funds than first labelled; see `data/processed/fund_code_audit.csv` |
| `data/raw/real_funds_nav.csv` (optional) | Real NAVs added by `scripts/fetch_real_funds.py`, including a Nifty 50 index fund used as a benchmark proxy |

---

## How to run

```
pip install -r requirements.txt

# Core pipeline
python scripts/etl_pipeline.py            # clean data, rebuild the SQLite database
python scripts/compute_metrics.py         # scorecard on the simulated NAVs

# Validation and real-data layer
python scripts/validate_data_realism.py   # -> reports/Data_Realism_Report.md
python scripts/fetch_real_funds.py        # OPTIONAL, needs internet: more real funds + Nifty 50 proxy
python scripts/real_fund_lab.py           # -> fund_performance/real_funds_scorecard.csv + data/processed/real_*.csv
python scripts/advanced_simulations.py    # -> Monte Carlo and Efficient Frontier charts (real NAVs)
python scripts/sip_continuity_v2.py       # SIP continuity diagnostic

# App
streamlit run app.py
```

## Scripts

| Script | Purpose |
| :--- | :--- |
| `etl_pipeline.py` | Stage 1 clean, Stage 2 load into SQLite from `schema.sql` |
| `compute_metrics.py` | Metrics and fund score; reconciles against `fund_scorecard.csv` |
| `recommender.py` | Top-5 funds by risk profile |
| `live_nav_fetch.py` | Download full NAV history for 6 verified AMFI codes from mfapi.in into `data/raw/live_fetched_all_schemes.csv` |
| `fetch_real_funds.py` | Find more funds by name search, verify, download; adds Nifty 50 benchmark proxy |
| `real_fund_lab.py` | Analytics on real NAVs; back-adjusts NAV unit changes and logs them |
| `advanced_simulations.py` | Markowitz frontier and Monte Carlo SIP projection on real NAVs |
| `validate_data_realism.py` | Compares project data with AMFI figures and real NAVs |
| `sip_continuity_v2.py` | Tests whether SIP data behaves monthly; recalibrated at-risk rule |
| `email_report.py` | Builds an HTML top-5 email preview |
| `schedule_etl.bat` | Full scheduled pipeline for Windows Task Scheduler |

## Streamlit pages

Overview, Fund Performance, SIP Analytics, Advanced, **Data Trust** (real vs simulated evidence), **Real Funds Lab** (real NAV analytics).

## Known limitations

* The simulated fund-level series cannot support market conclusions; Alpha, Beta, VaR and rankings from them are demonstrations of method.
* The Real Funds Lab ships with 5 verified funds (4 equity, 1 money market). Beta and alpha need a benchmark; run `fetch_real_funds.py` to add one.
* Markowitz uses a 5-year in-sample window with a 40% cap per fund; Monte Carlo assumes the 2021-2026 return pattern repeats.
* The SIP transaction table is not monthly-regular (only 9% of gaps are 25-35 days), so churn and continuity numbers are method demos.
* The Power BI file, notebook outputs 03 to 05 and the PDF/PPTX were built before the validation work; `reports/Final_Report.md` is the corrected source. Regenerate the PDF/PPTX from it.
* `email_report.py` does not send mail by default.
