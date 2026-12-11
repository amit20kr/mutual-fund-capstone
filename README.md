# Mutual Fund Analytics Capstone

Analyze direct-growth fund returns and Indian mutual fund industry flows from a frozen, offline snapshot. Open **Findings** for the three business questions and **Data Trust** for the validation record. The **Sandbox** isolates the original method exercises and their simulated identities.

## Run offline

Use Python 3.12. Install the requirements before going offline.

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

The committed database and scorecards are ready for the demo. To verify the inputs and rebuild them:

```powershell
python scripts/etl_pipeline.py
python scripts/compute_metrics.py
python scripts/real_fund_lab.py
python scripts/validate_data_realism.py
```

Install development requirements and run the data-contract checks after setup.

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Optional online refresh: `python scripts/fetch_real_funds.py`. It verifies the entire scheme roster, rejects later first dates or earlier last dates, and rejects per-scheme row losses above 1% before publishing. Rebuild the warehouse and analytics after a successful refresh. The committed snapshot remains the demo reference. Intentional provider restatements require an explicit flag and reason, following the [refresh review procedure](docs/REFRESH.md).

## Evidence

| Input | Provenance |
| --- | --- |
| Real NAV snapshot | 68,979 observations for 21 direct-growth schemes, retrieved on 11 December 2026. Four active funds in each of large, mid, small and flexi cap, plus four index funds and one designated Nifty 50 index-fund proxy. Source files and dates are under `data/raw` and `data/reference`. |
| Monthly SIP contributions | 40 of 48 months matched originally, 8 corrected, 48/48 after correction at a ₹0 crore tolerance. [Correction log](data/reference/sip_correction_log.csv) and dated reference preserve the change history for January 2022 to December 2025. |
| Fund-house average AUM | AMFI October–December 2025, excluding domestic fund-of-funds assets. The published table lists 51 numeric fund-house AUM rows and one house without a reported value. |
| Method sandbox | Original fund NAVs, benchmarks and investor transactions are simulated. Other supplied industry and holdings fields have unverified lineage and stay outside the findings. |

The build never updates the AMFI reference in place. If AMFI revises the series, record a new dated reference, compare keyed differences and review any input corrections before selecting the new vintage. [AMFI SIP contributions](https://www.amfiindia.com/mutual-fund) · [AMFI fund-house AUM](https://portal.amfiindia.com/AUMReport_Rpt_Po.aspx?dtAUM=01-Oct-2025&qt=October+-+December+2025&rpt=fwise)

## Study and deliverables

- Q1 compares **four large-cap funds** with a Nifty 50 index-fund proxy across 456 overlapping three-year fund-windows, grouped by endpoint year. A four-index-fund tracking envelope defines ties only where all peers have coverage. Mid, small and flexi cap performance is outside this benchmark conclusion.
- Q2 compares **464 three-year and 464 ten-year SIP fund-windows** from the same 16 active funds and 29 endpoint months, split by category. The broader computed three-year sample contains 1,824 windows, with only the paired subset used in this chart.
- Q3 describes SIP contribution growth and **Q4 2025 concentration**. Top-five share is 55.85% across 51 fund houses. One AUM snapshot cannot establish a concentration trend.
- [Findings and limitations](reports/Final_Report.md) traces each result to its SQL and dashboard chart.
- [Interview guide](docs/INTERVIEW_GUIDE.md) includes evidence-backed résumé bullets.
- [Warehouse dictionary](sql/data_dictionary.md) documents the source boundaries.
- `notebooks/` contains method examples. Notebook 01 includes an explicitly optional online provider fetch. Notebooks 03–05 ship with cleared outputs. The historical PDF, PowerPoint, and Power BI files are preserved in the Phase 0 Git commit and are retired from this deliverable.
- `reports/adv_analytics/` contains the optional Markowitz and simulation appendix. Rebuild it with `python scripts/advanced_simulations.py`.
- [Audit history and modification closure](docs/audit/Approved_Modifications.md) distinguishes the pre-remediation baseline from the revised demo.
