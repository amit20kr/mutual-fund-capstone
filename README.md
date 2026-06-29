# Bluestock MF Capstone

This project is a data engineering and analytics capstone provided by Bluestock Fintech. The objective is to build a full-stack **Mutual Fund Analytics Platform** that ingests publicly available data, transforms it through an ETL pipeline, stores it in an SQLite database, and presents insights via a dashboard.

This repository is being built step-by-step.

## Day 1: Environment Setup & Data Ingestion

The goal of Day 1 was to initialize the project, set up the Python environment, and perform initial raw data ingestion and diagnostics.

### 1. Environment
- Initialized Python virtual environment (`venv`) using Python 3.12.
- Created `requirements.txt` with pinned dependencies (pandas, numpy, requests, etc.).
- Configured `.gitignore` to prevent raw CSV files and databases from being pushed to version control, complying with project rules.

### 2. Directory Structure
```
.
├── data/
│   ├── raw/             # Contains the 10 core CSV datasets (excluded from git)
│   └── processed/       # Contains diagnostic reports (e.g. data_quality_summary.csv)
├── notebooks/           # Interactive Jupyter Notebooks for analysis
├── scripts/
│   ├── data_ingestion.py
│   └── live_nav_fetch.py
├── requirements.txt
└── README.md
```

### 3. Scripts
- **`data_ingestion.py`:** Reads the raw datasets, outputs column schemas/shapes, checks for missing data (anomalies), and strictly validates that all `amfi_codes` in the `01_fund_master.csv` exist in the `02_nav_history.csv` table.
- **`live_nav_fetch.py`:** A demonstration ETL script that hits the `mfapi.in` REST API to download live, daily NAV data for 6 specific Bluechip schemes. It implements rate-limiting, 3-attempt retries, timeouts, and filters data to match the project scope (Jan 2022 to present).

### 4. Data Quality Report
The script generated a `data_quality_summary.csv` report showing 100% data integrity between the fund master and NAV history tables (40 out of 40 schemes match).

---

## Day 2: Data Cleaning & Validation

The goal of Day 2 was to sanitize and standardise the ingested data to prepare it for advanced analytics.

### 1. Data Cleaning Script (`scripts/data_cleaning.py`)
Developed a robust Python cleaning pipeline using `pandas` that executes the following transformations:
- **NAV History:** Forward-filled missing daily NAV values mapped to business days, ensured uniform date parsing (`datetime`), filtered non-positive NAVs, and computed percentage daily returns (`daily_return_pct`).
- **Fund Master:** Validated AMFI codes for uniqueness, restricted expense ratios to valid ranges (0.05% - 2.5%), and title-cased text categorizations.
- **Transactions:** Standardized string types, filtered invalid negative investment amounts, and isolated core tier cities (T30 and B30).
- **Scheme Performance:** Correctly normalized Maximum Drawdown records to represent financial losses consistently as negative values.

### 2. Output
Generated sanitized CSV outputs directly to the `data/processed/` directory, along with the `02_data_cleaning.ipynb` notebook detailing the step-by-step logic.

---

## Day 3: Exploratory Data Analysis (EDA)

The goal of Day 3 was to explore the structured datasets and uncover macro-trends regarding mutual fund adoption and performance.

### 1. EDA Pipeline (`scripts/run_eda_workflow.py` & `03_eda_analysis.py`)
Executed an automated EDA workflow using `matplotlib` and `seaborn` to generate visual insights. 
- Generated over 15 distinct charts highlighting key growth and distribution patterns.
- Created `reports/EDA_Findings.md` to document the key business takeaways.

### 2. Key Insights Discovered
- **AUM Dominance:** SBI's Asset Under Management stands out remarkably (approx. ₹12.5L Cr), indicating substantial scale dominance.
- **Retail Growth:** Systematic Investment Plan (SIP) inflows peaked at over ₹31,000 Cr monthly in late 2025, alongside industry folios nearly doubling since 2022.
- **Correlation:** High correlation (>0.90) between major Large Cap equity funds indicating similar underlying tracking profiles against NIFTY indices.
- **Demographics:** The 26-35 age bracket forms the largest investor cohort, while the older demographics demonstrate higher median SIP amounts.

---

## Day 4: Fund Performance Analytics

The goal of Day 4 was to compute key financial metrics for all 40 mutual fund schemes over a 3-year period (Jan 2022 to present) and generate a composite Fund Scorecard for downstream Dashboard Development.

### 1. Deliverables Generated
Analytical outputs are generated from `notebooks/04_performance_analytics.ipynb` and stored in the `fund_performance/` directory:
- `fund_scorecard.csv`: The final dataset combining all calculated metrics (CAGR, Sharpe, Sortino, Alpha, Beta, Max Drawdown) and the composite fund score for all 40 funds.
- `alpha_beta.csv`: Standalone CSV mapping the derived Alpha and Beta against the NIFTY100 benchmark.
- `benchmark_comparison.png`: A plotted visualization comparing the top 5 highest-scoring funds against NIFTY50 and NIFTY100 benchmarks (normalized).

### 2. Scripts
- **`build_analytics_notebook.py`:** Programmatically generates the `04_performance_analytics.ipynb` file from scratch, executing data loading, mathematical calculations (using `pandas`, `numpy`, `scipy.stats`), and visualizations (`matplotlib`, `seaborn`).

### 3. Data Analyst Disclosure: Synthetic Data
During internal auditing, it was determined that the `02_nav_history.csv` dataset provided for this capstone project contains **synthetic, randomized NAV values** that do not correlate with real-world historical market movements.
- Consequently, the calculated **Beta** values against real-world benchmarks like NIFTY100 are near-zero.
- The resulting **Alpha** values and **Maximum Drawdowns** represent the statistical artifacts of this randomized data rather than genuine fund manager outperformance.
- While the mathematical formulas and pipelines executed in this repository are 100% correct and industry-standard, the output numbers in `fund_scorecard.csv` must be treated as mock data when imported into Power BI/Tableau.
