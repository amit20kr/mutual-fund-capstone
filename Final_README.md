# Mutual Fund Analytics Platform - Bluestock Fintech Capstone

## Project Overview
This project is an end-to-end data engineering and analytics capstone provided by Bluestock Fintech. The objective is to build a full-stack **Mutual Fund Analytics Platform** that ingests publicly available data from AMFI India, transforms it through a robust ETL pipeline, stores it in a relational SQLite database, and presents actionable insights via an interactive Power BI / Tableau dashboard.

**Key Goals:**
- Build an automated ETL pipeline using Python.
- Design a normalized 5-table star schema.
- Perform comprehensive Exploratory Data Analysis (EDA) on NAV and AUM data.
- Compute risk-return metrics (Sharpe, Alpha, Beta, Max Drawdown).
- Analyze investor transactions and demographic cohorts.
- Build a live, multi-page dashboard to compare funds against benchmarks.


## Required Environment & Tech Stack
- **Language**: Python 3.10+
- **Data Manipulation**: Pandas (2.0+), NumPy (1.24+)
- **Visualization**: Matplotlib (3.7+), Seaborn (0.12+), Plotly (5.x)
- **Database**: SQLite3 (Local built-in) / SQLAlchemy (2.0 ORM)
- **Analytics & Statistics**: SciPy (1.10+)
- **Notebooks**: Jupyter Lab (4.x) / VS Code with Jupyter extension
- **Dashboard**: Power BI Desktop / Tableau Desktop
- **Version Control**: Git & GitHub
- **API Client**: Requests (2.30+) for live NAV REST API calls
- **Reporting**: ReportLab / MS Word / PowerPoint

## Data Sources & Datasets
Data is sourced from publicly available financial data providers without authentication requirements:
- **AMFI India** (amfiindia.com): NAV, AUM, Folio, SIP data
- **mfapi.in**: Historical NAV API (`api.mfapi.in/mf/{code}`)
- **mfdata.in**: NAV & Expense Ratios
- **NSE/BSE India**: Benchmark Index Prices

**10 Core Datasets Provided:**
1. `01_fund_master.csv` - Master list of 40 schemes (category, risk grade, expense ratio).
2. `02_nav_history.csv` - ~46,000 rows of daily NAV history (Jan 2022 - May 2026).
3. `03_aum_by_fund_house.csv` - Quarterly AUM for top 10 AMCs.
4. `04_monthly_sip_inflows.csv` - Month-wise SIP inflows, active accounts.
5. `05_category_inflows.csv` - Net inflows by fund category (Large Cap, Mid Cap, etc.).
6. `06_industry_folio_count.csv` - Total folios segmented by equity/debt/hybrid.
7. `07_scheme_performance.csv` - Pre-computed metrics for validation.
8. `08_investor_transactions.csv` - ~32,000 simulated SIP/Lumpsum/Redemption records.
9. `09_portfolio_holdings.csv` - Top equity holdings (stock, weight, sector) per fund.
10. `10_benchmark_indices.csv` - Daily closing values for Nifty 50, Nifty 100, BSE SmallCap, etc.

## 7-Day Project Roadmap

### Day 1: Project Setup + Data Ingestion (ETL)
- **Focus**: Environment configuration and raw data ingestion.
- **Tasks**:
  - Set up folder structure and virtual environment.
  - Install dependencies (`requirements.txt`).
  - Write Python scripts to load the 10 CSV datasets using Pandas.
  - Fetch live NAV data from `mfapi.in` for 5 selected schemes and save as raw CSVs.
  - Initialize Git repo and make the first commit.

### Day 2: Data Cleaning + SQL Database Design
- **Focus**: Data quality validation and relational modeling.
- **Tasks**:
  - Clean `nav_history`, `investor_transactions`, and `scheme_performance` (handle nulls, forward-fill holidays, duplicates, standardizing types).
  - Design a star schema (e.g. `dim_fund`, `dim_date`, `fact_nav`, `fact_transactions`, `fact_performance`) and write SQL DDL statements.
  - Load the cleaned datasets into `bluestock_mf.db` (SQLite).
  - Write 10 analytical SQL queries (Top 5 AUM, average NAV, YoY growth).
  - Create a data dictionary.

### Day 3: Exploratory Data Analysis (EDA)
- **Focus**: Finding trends and visualizing data.
- **Tasks**:
  - Plot daily NAV trends (2022-2026) across schemes highlighting market events.
  - Visualize AUM growth by AMC and SIP inflows over time.
  - Map demographic (age group) and geographic (State, T30 vs B30) investor distribution.
  - Compute a correlation matrix for NAV returns of selected funds.
  - Document 10 key EDA findings in `EDA_Analysis.ipynb`.

### Day 4: Fund Performance Analytics
- **Focus**: Risk-adjusted returns and benchmarking.
- **Tasks**:
  - Calculate daily returns and CAGR for 1yr, 3yr, 5yr periods.
  - Compute Sharpe Ratio, Sortino Ratio, Alpha, Beta, and Maximum Drawdown.
  - Build a 0-100 composite Fund Scorecard based on multiple weighted metrics.
  - Plot top funds against benchmark indices (Nifty 50/100) and measure tracking error.
  - Export metrics to CSVs for the dashboard.

### Day 5: Dashboard Development (Power BI / Tableau)
- **Focus**: Interactive reporting and BI modeling.
- **Tasks**:
  - Connect BI tool directly to the SQLite database via ODBC.
  - **Page 1: Industry Overview** (KPI cards, AUM by AMC, long-term trends).
  - **Page 2: Fund Performance** (Risk/Return scatter plot, scorecard table, NAV vs Benchmark chart).
  - **Page 3: Investor Analytics** (Map visual, demographics donut charts, transaction split).
  - **Page 4: SIP & Market Trends** (Dual-axis charts, inflow heatmaps).
  - Add tooltips, drill-through capabilities, and Bluestock branding.

### Day 6: Advanced Analytics + Risk Metrics
- **Focus**: Financial risk modeling and recommendation logic.
- **Tasks**:
  - Compute Historical Value at Risk (VaR) and Conditional VaR (CVaR).
  - Calculate Rolling 90-day Sharpe Ratios.
  - Perform investor cohort analysis (tenure vs. average SIP amount).
  - Analyze sector concentration risk (Herfindahl-Hirschman Index - HHI).
  - Build a simple Python-based fund recommender system based on investor risk appetite.

### Day 7: Final Report + Presentation + Deployment
- **Focus**: Documentation and stakeholder communication.
- **Tasks**:
  - Write a comprehensive Final PDF Report (Executive Summary, Architecture, Findings).
  - Create a 12-slide presentation deck.
  - Clean and document all Python scripts (add docstrings, remove debug prints).
  - Finalize this `README.md` file.
  - Push the complete, finalized codebase to GitHub (tag v1.0 release).
