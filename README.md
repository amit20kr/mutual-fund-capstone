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

Install development requirements and run the ten data-contract checks with one command after setup.

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Optional online refresh: `python scripts/fetch_real_funds.py`. It verifies the entire scheme roster before publishing an updated NAV snapshot. Rebuild the warehouse and analytics after a successful refresh. The frozen roster lists each approved code, growth ISIN, category, source endpoint and benchmark flag.

## Evidence

| Input | Provenance |
| --- | --- |
| Real NAV snapshot | 68,979 observations for 21 direct-growth schemes, retrieved on 11 December 2026. Four active funds in each of large, mid, small and flexi cap, plus four index funds and one designated Nifty 50 index-fund proxy. Source files and dates are under `data/raw` and `data/reference`. |
| Monthly SIP contributions | 48/48 months match AMFI from January 2022 to December 2025 at a ₹0 crore tolerance. The reference filename records its vintage and every row records its source and retrieval date. |
| Fund-house average AUM | AMFI October–December 2025, excluding domestic fund-of-funds assets. The published table lists 51 numeric fund-house AUM rows and one house without a reported value. |
| Method sandbox | Original fund NAVs, benchmarks and investor transactions are simulated. Other supplied industry and holdings fields have unverified lineage and stay outside the findings. |

The build never updates the AMFI reference in place. If AMFI revises the series, record a new dated reference, compare keyed differences and review any input corrections before selecting the new vintage. [AMFI SIP contributions](https://www.amfiindia.com/mutual-fund) · [AMFI fund-house AUM](https://portal.amfiindia.com/AUMReport_Rpt_Po.aspx?dtAUM=01-Oct-2025&qt=October+-+December+2025&rpt=fwise)

## Study and deliverables

- [Findings and limitations](reports/Final_Report.md) traces each result to its SQL and dashboard chart.
- [Interview guide](docs/INTERVIEW_GUIDE.md) includes evidence-backed résumé bullets.
- [Warehouse dictionary](sql/data_dictionary.md) documents the source boundaries.
- `notebooks/` contains offline method examples. Notebooks 03–05 ship with cleared outputs. The historical PDF, PowerPoint, and Power BI files are preserved in the Phase 0 Git commit.
- `reports/adv_analytics/` contains the optional Markowitz and simulation appendix. Rebuild it with `python scripts/advanced_simulations.py`.
