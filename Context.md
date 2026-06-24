# Context Transfer: Bluestock Fintech MF Capstone
**Generated:** 24 June 2026  
**Intern:** Amit Kumar (`amit.kumar.min23`)  
**Project:** Capstone Project I — Mutual Fund Analytics Platform  
**Current Day:** Day 2 of 7 (Data Cleaning + SQL Database Design)

---

## 1. Project Overview

### What This Is
A 7-day, end-to-end **Mutual Fund Analytics Platform** built individually as part of a 2-month internship at **Bluestock Fintech Pvt. Ltd.**

The platform covers the full data engineering stack:
- ETL pipeline from AMFI India public data
- SQLite relational database (star schema)
- Exploratory Data Analysis with 15+ charts
- Risk-adjusted performance metrics (Sharpe, Sortino, Alpha, Beta, VaR)
- Interactive dashboard in Power BI / Tableau
- Investor cohort and demographic analysis
- Final PDF report + 12-slide presentation

### Key Stats
- 40 mutual fund schemes tracked
- 10 datasets provided / generated
- ~87,000+ total rows across all datasets
- 4.5 years of NAV history (Jan 2022 to May 2026)
- Evaluated on 7 deliverables worth 100 marks total

### Source Document
`Bluestock_MF_Capstone_Project.pdf` — full 21-page project brief with schema, rubric, daily task breakdown, and dataset schemas. Uploaded and fully read in this session.

---

## 2. Internship Structure

### Duration
2 months (~44 working days). The capstone is one assignment within the internship.

### Daily Standup Requirement
Minimum **30 standups** must be logged at `workspace.bluestock.in/standup` over the 2-month period. The platform has a calendar view showing which days have been logged. Missing too many affects evaluation/certificate.

**Standup format:**
- **Title:** One-line summary of day's work (specific, not vague)
- **Category:** Data Analysis (pre-selected)
- **Description (optional but recommended):**
  ```
  Today's work:
  - [bullet list of tasks completed]
  
  Tomorrow's plan:
  - [next tasks]
  
  Blockers:
  - [anything blocking progress]
  ```

### Task Status (as of 24 June 2026)
| Task | Status |
|---|---|
| FAQ | Done |
| Document | In Progress |
| DAY 1 — Project Setup + Data Ingestion (ETL) | Done |
| Data Cleaning + SQL Database Design | In Progress |

---

## 3. Environment Decision: Local, Not Colab

### Decision: Use Local Machine (VS Code + Jupyter)
**Reason:** Power BI Desktop is a hard blocker for Colab. Day 5 (Dashboard Development) is worth 20% of the grade and produces a `.pbix` file that can only be created on a Windows desktop application. Colab storage also resets between sessions, making persistent SQLite DB management impractical.

### Colab Role
Scratch pad only — for testing quick Pandas operations. Nothing submitted comes from Colab.

### Local Setup Required
```
Python 3.11           (with "Add to PATH" checked during install)
VS Code               (with Python, Jupyter, GitLens, SQLite Viewer extensions)
Power BI Desktop      (free, Windows only — microsoft.com)
Virtual environment   (venv) inside project root
```

### VS Code + Jupyter Relationship
These are not alternatives — they serve different roles:
- **VS Code** → writing `.py` script files (deliverables)
- **Jupyter extension inside VS Code** → writing `.ipynb` notebooks (EDA, analytics)

Register the venv as a Jupyter kernel:
```bash
python -m ipykernel install --user --name=bluestock_venv --display-name "Bluestock MF"
```

---

## 4. Project Folder Structure

```
bluestock_mf_capstone/          ← Root — open this in VS Code
├── venv/                       ← Virtual environment (never edit manually)
├── requirements.txt
├── .gitignore                  ← Includes: venv/, *.db, data/raw/*.csv, *.pbix
├── README.md
│
├── data/
│   ├── raw/                    ← All source CSVs go here
│   ├── processed/              ← Cleaned CSVs output here
│   └── db/
│       └── bluestock_mf.db     ← SQLite database (NOT committed to Git)
│
├── notebooks/
│   ├── 01_data_ingestion.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── 03_eda_analysis.ipynb
│   ├── 04_performance_analytics.ipynb
│   └── 05_advanced_analytics.ipynb
│
├── scripts/                    ← .py deliverable files
│   ├── data_ingestion.py       ← Day 1 (loads all CSVs, prints diagnostics)
│   ├── live_nav_fetch.py       ← Day 1 (fetches NAV from mfapi.in API)
│   ├── data_cleaning.py        ← Day 2 (cleans all 10 datasets) ✓ WRITTEN
│   ├── load_to_db.py           ← Day 2 (loads cleaned CSVs into SQLite) ✓ WRITTEN
│   ├── compute_metrics.py      ← Day 4 (Sharpe, Sortino, Alpha, Beta, CAGR)
│   └── recommender.py          ← Day 6 (fund recommendation by risk appetite)
│
├── sql/
│   ├── schema.sql              ← Day 2 (CREATE TABLE DDL) ✓ WRITTEN
│   ├── queries.sql             ← Day 2 (10 analytical queries) ✓ WRITTEN
│   └── data_dictionary.md      ← Day 2 (column docs) ✓ WRITTEN
│
├── dashboard/
│   └── bluestock_mf.pbix       ← Day 5 (Power BI file)
│
└── reports/
    ├── Final_Report.pdf        ← Day 7
    └── Presentation.pptx       ← Day 7
```

---

## 5. Dataset Status

### The 10 Datasets and How to Get Them

| # | Filename | Rows | Source Type | Status |
|---|---|---|---|---|
| 01 | fund_master.csv | 40 | Generated via mfapi.in | ✓ Can generate now |
| 02 | nav_history.csv | ~46,000 | Generated via mfapi.in | ✓ Can generate now |
| 03 | aum_by_fund_house.csv | ~90 | Download from amfiindia.com | Pending |
| 04 | monthly_sip_inflows.csv | 48 | Download from AMFI Monthly Notes | Pending |
| 05 | category_inflows.csv | ~144 | Download from AMFI Monthly Notes | Pending |
| 06 | industry_folio_count.csv | 21 | Download from AMFI statistics page | Pending |
| 07 | scheme_performance.csv | 40 | Computed from nav_history (Day 4) | Will generate |
| 08 | investor_transactions.csv | ~32,000 | **Synthetic — must get from Bluestock** | Awaiting |
| 09 | portfolio_holdings.csv | ~320 | Download from AMFI Portfolio Holdings | Pending |
| 10 | benchmark_indices.csv | ~8,000 | Download from niftyindices.com | Pending |

### Critical Note on Dataset 08
`investor_transactions.csv` is **fully synthetic**, created by Bluestock for this project. It does not exist at any public URL. Must be received from the team lead or via the workspace. A clarification email was sent on 24 June 2026 asking for this.

### Download Links (for pending datasets)
```
AUM by Fund House (03):
https://www.amfiindia.com/research-information/aum-data/aum-fund-house-wise

Monthly SIP Inflows (04, 05):
https://www.amfiindia.com/research-information/amfi-monthly

Industry Folio Count (06):
https://www.amfiindia.com/investor-corner/knowledge-center/mutual-fund-statistics.html

Portfolio Holdings (09):
https://www.amfiindia.com/modules/PortfolioHoldings

Benchmark Indices (10):
https://www.niftyindices.com/reports/historical-data
(Select: Nifty 50, Nifty 100, Nifty Midcap 150 | Date range: Jan 2022 to May 2026)
```

### Generating Datasets 01 and 02 (mfapi.in)
The script `scripts/live_nav_fetch.py` was written in this session. It fetches from:
```
https://api.mfapi.in/mf/{scheme_code}
```
No authentication required. Returns JSON with `meta` (fund info) and `data` (NAV history).

**Key AMFI scheme codes confirmed from project brief:**
| Code | Scheme |
|---|---|
| 125497 | HDFC Top 100 Fund Direct |
| 119551 | SBI Bluechip Fund Direct |
| 120503 | ICICI Pru Bluechip Fund Direct |
| 118632 | Nippon India Large Cap Fund Direct |
| 119092 | Axis Bluechip Fund Direct |
| 120841 | Kotak Bluechip Fund Direct |

The full fetch script handles 20+ schemes, validates each API response, saves individual CSVs, and a combined `live_nav_all_schemes_YYYYMMDD.csv`.

---

## 6. Submission Process

### Platform
`workspace.bluestock.in/submission`

### Method
Google Drive folder link (NOT a direct GitHub link submission)

### Step-by-step
1. Create a Google Drive folder named `YourName_Submission` (e.g. `Amit_Kumar_Submission`)
2. Create exactly **5 sub-folders** inside it:
   - `Source Code` → all `.py` + `.ipynb` files
   - `Datasets` → cleaned CSVs from `data/processed/`
   - `Documentation` → Final Report PDF + data dictionary
   - `PPT / Slides` → `Presentation.pptx` (12 slides)
   - `Demo Video` → screen recording of dashboard walkthrough (OBS Studio recommended)
3. Right-click master folder → Share → "Anyone with the link" → role: **Viewer**
4. Paste link at `workspace.bluestock.in/submission` and submit

### Important Discrepancy
The PDF says GitHub is the submission method. The actual portal uses Google Drive. Include source code in the `Source Code` sub-folder. GitHub repo is still worth maintaining for version control and as a portfolio piece, but the formal submission goes via Drive.

### Demo Video
Required sub-folder not mentioned in the PDF. Needs a screen recording tool. Suggested: OBS Studio (free). Should cover the Power BI dashboard walkthrough.

### Deadline
Not explicitly stated in the PDF or portal. Based on 7 working days from June 20 (project start), estimated final deadline is **Monday, June 30, 2026**. A clarification email was sent to confirm this.

---

## 7. GitHub Repository

### Decision: PRIVATE During Internship
Rationale: The intern signed an NDA. `08_investor_transactions.csv` is Bluestock IP (synthetic data). The project methodology is from an internal Bluestock document.

### Setup
```bash
# Create PRIVATE repo on github.com first, then:
git init
git remote add origin https://github.com/yourusername/bluestock-mf-capstone.git
git branch -M main

# .gitignore must include:
venv/
__pycache__/
*.pyc
data/raw/*.csv
data/db/*.db     # PDF Section 7.2 explicitly flags this as common mistake
.env
*.pbix
```

Add team lead as collaborator: GitHub → Settings → Collaborators.

After internship ends, ask permission before making public for portfolio.

---

## 8. Database Architecture (Star Schema)

### Tables Built in schema.sql

| Table | Type | Rows | Key Columns |
|---|---|---|---|
| dim_fund | Dimension | 40 | amfi_code (PK), fund_house, category, expense_ratio_pct |
| dim_date | Dimension | ~1,675 | date_id (PK), year, month, quarter, is_weekday |
| fact_nav | Fact | ~46,000 | amfi_code (FK), nav_date (FK), nav, daily_return_pct |
| fact_transactions | Fact | ~32,000 | tx_id (PK), investor_id, amfi_code (FK), amount_inr, city_tier |
| fact_performance | Fact | 40 | amfi_code (FK), sharpe_ratio, alpha, beta, max_drawdown_pct |
| fact_portfolio | Fact | ~320 | amfi_code (FK), stock_symbol, weight_pct, sector |
| fact_aum | Fact | ~90 | fund_house, date, aum_crore |
| fact_sip_industry | Fact | 48 | month (PK), sip_inflow_crore, active_sip_accounts_crore |
| fact_category_inflows | Fact | ~144 | month, category, net_inflow_crore |
| fact_benchmark | Fact | ~8,000 | date, index_name, close, daily_return_pct |

### Key Design Decisions
- `dim_date` is auto-generated programmatically in `load_to_db.py` (no CSV needed)
- Business-day frequency (`freq="B"`) used for NAV reindexing to avoid calendar-day CAGR error (PDF Section 7.2)
- All indexes created on FK columns and date columns for dashboard query performance
- `*.db` excluded from Git (file can exceed GitHub 100MB limit)
- Foreign keys enabled via `PRAGMA foreign_keys = ON`

---

## 9. Files Written in This Session

All scripts are production-quality with docstrings, error handling, and logging.

### scripts/data_cleaning.py
Cleans all 10 datasets with dataset-specific logic:
- `clean_nav_history()` — date parsing (handles both DD-MMM-YYYY and DD-MM-YYYY), NAV > 0 filter, business-day reindex, ffill for holidays, `daily_return_pct` via `pct_change()`
- `clean_fund_master()` — amfi_code uniqueness, expense_ratio range check (0.05–2.5%), risk_category casing
- `clean_investor_transactions()` — transaction_type standardisation to Title case, amount > 0, city_tier to T30/B30 only, KYC validation
- `clean_scheme_performance()` — numeric validation, negative Sharpe warning, max_drawdown sign correction
- `clean_generic()` — reusable cleaner for datasets 03, 04, 05, 06, 09, 10
- Missing files are skipped with a warning rather than crashing the pipeline

### scripts/load_to_db.py
- Executes `schema.sql` DDL via raw `sqlite3` connection
- Auto-generates `dim_date` from Jan 2022 to Jun 2026
- Loads all 9 fact/dimension tables via SQLAlchemy `df.to_sql()`
- Converts datetime columns to ISO string format for SQLite compatibility
- Post-load verification: prints row count for every table
- Computes any missing `daily_return_pct` via SQL self-join as a fallback

### sql/schema.sql
- Full star schema DDL with all CREATE TABLE statements
- UNIQUE constraints on `(amfi_code, nav_date)` for fact_nav
- 10 performance indexes across all FK and date columns
- `PRAGMA journal_mode = WAL` for better write performance

### sql/queries.sql
10 analytical queries covering every evaluation criterion from the PDF:
1. Top 5 fund houses by AUM (latest quarter)
2. Average monthly NAV per fund (2024)
3. SIP inflow year-on-year growth
4. Total SIP amount by state + city_tier
5. Funds with expense_ratio < 1%
6. Best funds by 3-year CAGR per category (with RANK() window function)
7. T30 vs B30 SIP behaviour comparison
8. Top 5 most volatile funds by annualised std dev
9. Age group + gender vs average SIP amount
10. Funds beating their benchmark (positive alpha)
11. Bonus: Redemption rate per fund

### sql/data_dictionary.md
Full column documentation for all 10 datasets including types, descriptions, example values, formulas (for computed columns like Sharpe, CAGR), and key real-world anchor values.

---

## 10. Day-by-Day Remaining Plan

| Day | Date | Focus | Key Deliverables |
|---|---|---|---|
| ~~Day 1~~ | ~~Jun 20~~ | ~~Setup + ETL~~ | ~~data_ingestion.py, live_nav_fetch.py~~ |
| **Day 2** | **Jun 23-24** | **Cleaning + SQL** | **data_cleaning.py, schema.sql, queries.sql, bluestock_mf.db** |
| Day 3 | Jun 25 | EDA | EDA_Analysis.ipynb with 15+ charts |
| Day 4 | Jun 26 | Performance Analytics | CAGR, Sharpe, Alpha, Beta, Max Drawdown, Fund Scorecard |
| Day 5 | Jun 27 | Power BI Dashboard | 4-page .pbix file |
| Day 6 | Jun 28 | Advanced Analytics | VaR, CVaR, cohort analysis, recommender.py |
| Day 7 | Jun 30 | Report + Submission | Final_Report.pdf, Presentation.pptx, GitHub + Drive submit |

---

## 11. Pending Blockers

| Blocker | Action Taken | Resolution |
|---|---|---|
| Dataset 08 (investor_transactions.csv) not received | Clarification email sent 24 Jun | Awaiting reply from team lead |
| Final submission deadline not confirmed | Clarification email sent 24 Jun | Estimated Jun 30 |
| Demo video format/duration not specified | Clarification email sent 24 Jun | Awaiting reply |
| GitHub vs Google Drive submission conflict | Noted in email | Using Drive as primary, GitHub as backup |

---

## 12. Key Technical Decisions and Rationale

| Decision | Choice | Why |
|---|---|---|
| Local vs Colab | Local | Power BI Desktop is non-negotiable; Colab resets storage |
| SQLite vs PostgreSQL | SQLite | Dev environment, no server setup needed, PDF specifies SQLite for dev |
| Business days for NAV reindex | `freq="B"` | Avoids calendar-day vs trading-day CAGR computation error (PDF warns this) |
| .db in .gitignore | Yes | PDF Section 7.2 explicitly lists this as a common mistake |
| AUM units | aum_crore (not lakh_crore) | PDF warns against mixing units; scheme-level AUM is crore, industry AUM is lakh crore |
| GitHub visibility | Private | NDA signed; dataset 08 is Bluestock IP |
| Risk-free rate for Sharpe | 6.5% | RBI repo rate proxy as specified in the PDF Day 4 task |

---

## 13. Important Real-World Anchor Values

These are real AMFI-published figures embedded in the datasets. Use them to validate your data is correct.

| Metric | Value | Source |
|---|---|---|
| SBI MF AUM Dec 2025 | Rs. 12.50 lakh crore | AMFI Quarterly (largest AMC in India) |
| ICICI Pru MF AUM Dec 2025 | Rs. 10.74 lakh crore | AMFI Quarterly |
| HDFC MF AUM Dec 2025 | Rs. 9.30 lakh crore | AMFI Quarterly |
| SIP Inflow Dec 2025 | Rs. 31,002 crore | AMFI Monthly Note (all-time high) |
| Active SIP Accounts Dec 2025 | 9.35 crore | AMFI Monthly Note |
| Total MF Folios Dec 2025 | 26.12 crore | AMFI |
| Industry AUM Dec 2025 | Rs. 81 lakh crore | AMFI |
| HDFC Top 100 NAV Oct 2024 | Rs. 892.45 | mfapi.in code 125497 |

---

## 14. Day 2 Execution Commands

Run these from the project root in this exact order after placing files:

```bash
# Activate virtual environment first
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# Step 1: Generate datasets 01 and 02 from mfapi.in
python scripts/live_nav_fetch.py

# Step 2: Clean all available datasets
python scripts/data_cleaning.py

# Step 3: Build SQLite DB and load everything
python scripts/load_to_db.py

# Step 4: Run analytical queries to verify
sqlite3 data/db/bluestock_mf.db < sql/queries.sql

# Step 5: Git commit
git add scripts/data_cleaning.py scripts/load_to_db.py sql/schema.sql sql/queries.sql sql/data_dictionary.md
git commit -m "Day 2: Cleaned data + SQLite DB loaded"
git push origin main
```

---

*This document was generated at the end of the Day 2 session to enable seamless context transfer to future conversations.*