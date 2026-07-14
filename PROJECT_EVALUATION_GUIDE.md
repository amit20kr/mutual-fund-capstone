# Bluestock Mutual Fund Capstone — Evaluation Guide

Welcome to the Bluestock Mutual Fund Capstone Project! 

If you are evaluating this project from a Google Drive folder and cannot execute code locally, this guide will show you exactly where to find the proof for all deliverables and bonus challenges.

## 📊 Quick Links to Visual Proof

To quickly verify the quality of the analysis without running the code, please review these folders:
*   **Final Report:** `reports/Final_Report.pdf` (Contains the executive summary and insights)
*   **Presentation Slides:** `reports/Presentation.pptx`
*   **Dashboard Proof:** `dashboard/screenshots/` (Contains screenshots of all 4 interactive pages and functional slicers)
*   **Visual Analytics:** `reports/charts/` and `reports/adv_analytics/` (Contains all generated EDA and advanced mathematical charts like Monte Carlo & Efficient Frontier)

---

## 📂 Mapping Deliverables to Files

| ID | Required Deliverable | Where to find it |
| :--- | :--- | :--- |
| **D1** | ETL Pipeline | `scripts/etl_pipeline.py` & `notebooks/01_data_ingestion.ipynb` |
| **D2** | SQLite Database | `data/db/bluestock_mf.db` (Schema at `sql/schema.sql`) |
| **D3** | EDA Notebook | `notebooks/03_eda_analysis.ipynb` |
| **D4** | Performance Metrics | `scripts/compute_metrics.py`, `notebooks/04_performance_analytics.ipynb`, and `fund_performance/fund_scorecard.csv` |
| **D5** | Interactive Dashboard | `dashboard/bluestock_mf.pbix` (Power BI file). **Screenshots available in `dashboard/screenshots/`** |
| **D6** | Advanced Analytics | `notebooks/05_advanced_analytics.ipynb` and `scripts/recommender.py` |
| **D7** | Final Report & Slides | `reports/Final_Report.pdf` & `reports/Presentation.pptx` |

---

## 🌟 Bonus Challenges Completed

1.  **B1 (Cron Job Schedule):** `scripts/schedule_etl.bat`
2.  **B2 (Streamlit App alternative to Power BI):** `app.py` at the root folder.
3.  **B3 (Monte Carlo Simulation):** Implemented in `notebooks/05_advanced_analytics.ipynb`. (Visual proof at `reports/adv_analytics/06_monte_carlo_nav_projection.png`)
4.  **B4 (Markowitz Efficient Frontier):** Implemented in `notebooks/05_advanced_analytics.ipynb`. (Visual proof at `reports/adv_analytics/07_markowitz_efficient_frontier.png`)
5.  **B5 (Automated Email Report):** `scripts/email_report.py`

---

## ⚙️ How to run the project locally (Optional)

If you wish to execute the project on your machine:
1.  Ensure Python 3.9+ is installed.
2.  Run `pip install -r requirements.txt`.
3.  To run the ETL: `python scripts/etl_pipeline.py`
4.  To calculate metrics: `python scripts/compute_metrics.py`
5.  To view the Streamlit web dashboard: `streamlit run app.py`
