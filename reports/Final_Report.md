# Bluestock Mutual Fund Analytics: Capstone Project Final Report

**Date:** July 2026  
**Scope:** 40 Mutual Fund Schemes across Equity and Debt

> **Synthetic Data Disclosure**: This project uses simulated datasets generated to mirror realistic Indian mutual fund market dynamics. All rupee figures (AUM, SIP inflows), return metrics, risk metrics, and derived analytics are computed from this synthetic dataset and **do not represent real market data or actual fund performance**. They are intended for academic analysis and demonstration purposes only.

## 1. Executive Summary

This project successfully implements an end-to-end analytics pipeline for mutual fund data spanning January 2022 to May 2026. All required deliverables have been met, providing programmatic extraction, robust database storage, and advanced financial modeling.

Key achievements:
- **ETL Automation**: Zero-touch pipeline ingesting daily NAVs and generating a normalized SQLite schema (`bluestock_mf.db`).
- **Mathematical Accuracy**: Single-source-of-truth calculations for Sharpe, Beta, VaR, and CAGR using rigorous calendar-day annualizations.
- **Advanced Modeling**: Monte Carlo simulations and Markowitz Portfolio Optimization provide quantitative risk assessment beyond simple trailing returns.

## 2. Key Market Insights (EDA)

1. **SBI Dominance** *(synthetic dataset)*: SBI's AUM in 2025 appears dominant at around ₹12.5L Cr, significantly larger than competitors in the simulated data — representative of the winner-takes-most distribution seen in concentrated distribution-network industries.
2. **Retail Confidence (SIPs)** *(synthetic dataset)*: Monthly SIP inflows show a continuous upward trajectory in the simulation, hitting a peak of over ₹31,000 Cr in late 2025 — the trend direction (not the specific figure) is consistent with the broader retail participation growth visible in public AMFI aggregate data.
3. **Demographic Shift**: The 26-35 age group forms the largest cohort of investors, though older demographics show higher median investment amounts.
4. **Fund Correlation Trap**: Most Large Cap funds (HDFC, SBI, ICICI) show correlations exceeding 0.90, offering minimal diversification benefits when grouped.

## 3. Performance Metrics & Top Funds

Based on our multi-factor scoring (30% Returns, 25% Sharpe, 20% Alpha, 15% Expense Ratio, 10% Drawdown):

- **Top Large Cap**: HDFC Top 100 Fund - Direct (highest alpha in the synthetic dataset)
- **Top Mid Cap**: HDFC Mid-Cap Opportunities Fund - Regular (highest 3Y CAGR ~32% in the synthetic dataset)
- **Top Small Cap**: Nippon India Small Cap Fund (best risk-adjusted Sortino ratio in the synthetic dataset)

> **Alpha/Beta Caveat**: Alpha and Beta values are computed via OLS regression of fund daily returns against NIFTY benchmark returns in the synthetic dataset. These values are artifacts of the simulated return correlation structure and **do not represent real fund manager skill or actual market exposure**. Interpretation follows the same synthetic-data caution applied to Monte Carlo and Markowitz outputs elsewhere in this report.

> **Rolling Sharpe Consistency**: All rolling Sharpe ratios (90-day window displayed in Section 4) were regenerated using an identical risk-free rate of **6.5% p.a. (RF=0.065)**, the same basis used for `fund_scorecard.csv`. Earlier ad-hoc computations that may have omitted the RF deduction have been overwritten by `scripts/regen_rolling_sharpe.py`.

*See `fund_scorecard.csv` for the complete ranking.*

## 4. Advanced Analytics & Risk (Bonus Challenges)

- **Value at Risk (VaR)**: Small Cap funds exhibit 95% Daily VaRs exceeding -2.5%, indicating high downside risk during market corrections (e.g., April 2024).
- **Monte Carlo Projection**: 5-Year NAV projections for SBI Bluechip using Geometric Brownian Motion indicate significant upside potential but wide uncertainty bands. (*Note: Projections are simulated artifacts, not real forecasts.*)
- **Efficient Frontier (Markowitz)**: Optimization across a diverse 5-fund portfolio reveals that maximum Sharpe requires a mix of 60% Equity / 40% Gilt, significantly reducing volatility compared to pure equity allocations.

## 5. Technical Implementation Details

- **Database**: SQLite3 (`fact_nav`, `dim_fund`, `fact_transactions`, etc.)
- **Orchestration**: `etl_pipeline.py` sequences ingestion and cleaning.
- **Automation**: `schedule_etl.bat` configures daily execution at 8 PM.
- **Interactive Dashboards**: Power BI `.pbix` and Streamlit `app.py` for dynamic filtering.
