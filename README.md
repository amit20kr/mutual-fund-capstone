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
