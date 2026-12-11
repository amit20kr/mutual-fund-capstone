# Project Summary: Mutual Fund Analytics

**Author:** Amit Kumar | **Stack:** Python (pandas, NumPy, SciPy, Matplotlib, Plotly), SQL (SQLite), Power BI, Streamlit, Jupyter

## 1. What the project does (one minute)

Mutual funds are baskets of investments bought through monthly SIPs or lump sums. Each fund has a daily price called NAV. This project:

1. **Cleans** raw fund, NAV, SIP and investor files with a Python ETL.
2. **Stores** them in a star-schema SQLite database.
3. **Analyses** them with SQL and a metrics engine (returns, risk, a fund score).
4. **Shows** results in a Power BI dashboard and a 6-page Streamlit app.
5. **Validates** its own data against AMFI figures and real fund NAVs.
6. **Re-runs the key analytics on real NAVs** (Real Funds Lab).

Flow: raw CSV -> clean -> database -> metrics -> dashboards -> validation -> real-data analytics.

## 2. Which data is real, which is simulated

| Data | Status |
|---|---|
| Monthly SIP inflows, fund-house AUM | **Real** (match AMFI; checked) |
| NAV history (40 funds), benchmark indices, investor transactions | **Simulated** (fail realism checks) |
| `live_fetched_*` NAV files, optional `real_funds_nav.csv` | **Real** (mfapi.in) |

Scale: 40 funds (34 equity, 6 debt), 46,000 NAV rows (Jan 2022 to May 2026), 32,778 transactions from 5,000 investors, 10 raw datasets. The Real Funds Lab has 5 verified funds with history from 2013.

## 3. Folder guide

| Path | What it is |
|---|---|
| `README.md` | Evaluator guide, deliverables map, provenance, run order |
| `app.py` | Streamlit app: Overview, Fund Performance, SIP Analytics, Advanced, **Data Trust**, **Real Funds Lab** |
| `requirements.txt` | Python libraries (now includes streamlit) |
| `data/raw/` | Original 10 CSVs plus real NAV downloads (`live_fetched_*`, optional `real_funds_nav.csv` and `real_funds_catalog.csv`) |
| `data/processed/` | Cleaned tables plus analysis outputs, including `fund_code_audit.csv`, `real_*.csv`, `sip_continuity_v2*.csv` |
| `data/db/mf_analytics.db` | SQLite warehouse (star schema) |
| `sql/` | `schema.sql`, `queries.sql` (10 queries with window functions), `data_dictionary.md` |
| `notebooks/` | 01 ingestion, 02 cleaning, 03 EDA, 04 performance, 05 advanced analytics |
| `fund_performance/` | `fund_scorecard.csv` (simulated NAVs), `real_funds_scorecard.csv` (real NAVs), `alpha_beta.csv` |
| `dashboard/` | Power BI file and screenshots |
| `reports/` | `Final_Report` (md and pdf), `Presentation.pptx`, `Data_Realism_Report.md`, charts |
| `docs/` | This summary and the interview guide |

### Scripts

| Script | Purpose |
|---|---|
| `etl_pipeline.py` | Clean (fix dates, remove invalid NAVs, fill business days, validate ranges) then load SQLite |
| `compute_metrics.py` | CAGR, Sharpe, Sortino, Alpha/Beta, VaR, drawdown, weighted fund score; reconciles to the reference scorecard |
| `recommender.py` | Top-5 funds for a chosen risk level |
| `live_nav_fetch.py` | Downloads 6 verified schemes from mfapi.in |
| `fetch_real_funds.py` | **New.** Finds more funds by name search, verifies them, adds a Nifty 50 index fund as benchmark proxy |
| `real_fund_lab.py` | **New.** Real-NAV scorecard, SIP XIRR, rolling returns, correlation; back-adjusts NAV unit breaks |
| `advanced_simulations.py` | **New.** Markowitz frontier and Monte Carlo SIP projection on real NAVs |
| `validate_data_realism.py` | **New.** 11 checks of project data against AMFI figures and real NAVs |
| `sip_continuity_v2.py` | **New.** Tests whether SIP data is monthly-regular and recalibrates the at-risk rule |
| `email_report.py` | Builds an HTML email preview (send is disabled) |
| `schedule_etl.bat` | Full scheduled pipeline for Windows Task Scheduler |

## 4. Key ideas in simple words

| Term | Meaning |
|---|---|
| ETL | Extract, Transform, Load: read files, clean them, put them in a database |
| Star schema | Fact tables (events and numbers) linked to dimension tables (descriptions) |
| NAV | Price of one unit of a fund |
| SIP / XIRR | Fixed monthly investment / yearly return that accounts for when each instalment went in |
| CAGR | Average yearly growth over a period |
| Sharpe / Sortino | Return per unit of risk / per unit of downside risk |
| Alpha / Beta | Extra return vs the market / how strongly a fund follows the market |
| VaR / CVaR | Loss exceeded on the worst 5% of days / average loss on those days |
| Max drawdown | Largest fall from a peak |
| Rolling 3Y return | Return of every possible 3-year holding, showing the spread of outcomes |
| Efficient frontier | Best return available for each level of risk across fund mixes |
| Monte Carlo (block bootstrap) | Many simulated futures built from random blocks of real past returns |

## 5. Headline results

- **Validation:** 11 checks; industry tables pass, simulated fund series fail (benchmark correlation -0.002; fell 0.03% on a day real funds fell 6.62%).
- **Real funds:** equity 3Y CAGR 11.7% to 17.7%; max drawdowns -33% to -40%; equity correlation 0.73 to 0.89; 3-year SIP XIRR only 6.5% to 8.8% vs 11.8% to 20.6% over 10 years.
- **Data quality:** a 100x NAV unit break (HDFC Money Market, 30 Aug 2015) detected, back-adjusted and logged.
- **Frontier (5Y, max 40%/fund):** Max Sharpe 12.5% return, 8.4% volatility, Sharpe 0.71.
- **Monte Carlo (Rs 10,000/month, 10 years, Rs 12L invested):** median Rs 24.4L (equity) and Rs 21.3L (60/40).

## 6. Known limitations

- Warehouse fund-level data is simulated; its scores, rankings, Alpha/Beta and VaR are method demos.
- `fetch_real_funds.py` was tested offline against a mock, not the live API.
- Frontier is in-sample (5 years); Monte Carlo assumes 2021-2026 returns repeat.
- Power BI file and notebooks 03 to 05 predate the validation; the report and scripts hold the corrected logic.
- `email_report.py` does not send mail.

## 7. One-sentence description

"An end-to-end mutual fund analytics project: Python ETL to a star-schema database, SQL and risk metrics, Power BI and Streamlit dashboards, an automated validation suite against AMFI and real NAVs, and a Real Funds Lab with SIP XIRR, an efficient frontier and a Monte Carlo SIP projection on real data."
