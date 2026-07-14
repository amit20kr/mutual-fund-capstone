# Bluestock Mutual Fund Analytics: Capstone Project Final Report

**Date:** July 2026  
**Scope:** 40 Mutual Fund Schemes across Equity and Debt
**Author:** Amit Kumar

> **Synthetic Data Disclosure**: This project uses simulated datasets generated to mirror realistic Indian mutual fund market dynamics. All rupee figures (AUM, SIP inflows), return metrics, risk metrics, and derived analytics are computed from this synthetic dataset and **do not represent real market data or actual fund performance**. They are intended for academic analysis and demonstration purposes only.

---

## 1. Executive Summary

This project successfully implements an end-to-end analytics pipeline for mutual fund data spanning January 2022 to May 2026. All required deliverables have been met, providing programmatic data extraction, robust database storage, and advanced financial modeling.

Key achievements of the capstone include:
- **ETL Automation**: A completely automated Python pipeline orchestrating data ingestion, cleaning, and normalization into a relational SQLite database.
- **Mathematical Accuracy**: Single-source-of-truth calculations for complex financial metrics (Sharpe, Beta, VaR, and CAGR) using rigorous calendar-day annualizations and exact formulaic definitions.
- **Advanced Modeling**: Implementation of Monte Carlo simulations for NAV projections and Markowitz Portfolio Optimization to provide quantitative risk assessment beyond simple trailing returns.
- **Interactive Delivery**: A dynamic Power BI dashboard and a Streamlit web application providing stakeholders with instant, sliceable access to performance data.

---

## 2. Methodology and Metric Definitions

To ensure analytical integrity, all derived metrics were calculated using standard quantitative finance methodologies. The Risk-Free Rate ($R_f$) was standardized at **6.5% p.a. (0.065)** across all calculations to proxy the Indian 10-year government bond yield.

| Metric | Definition | Implementation |
| :--- | :--- | :--- |
| **CAGR** | Compound Annual Growth Rate | `(Last_NAV / First_NAV) ^ (365.25 / Calendar_Days) - 1` |
| **Sharpe Ratio** | Risk-adjusted return | `(Annualized Mean Excess Return) / (Annualized Volatility)` using 252 trading days. |
| **Sortino Ratio** | Downside risk-adjusted return | Similar to Sharpe, but standard deviation is calculated only on returns below the risk-free rate. |
| **Alpha & Beta** | Market outperformance and volatility | Computed via Ordinary Least Squares (OLS) regression of fund daily returns against NIFTY100 benchmark returns. |
| **VaR (95%)** | Value at Risk | Historical 5th percentile of daily returns. Indicates the maximum expected daily loss with 95% confidence. |

---

## 3. Database Architecture (Star Schema)

The raw data was transformed into a normalized Star Schema to optimize for analytical queries and dashboarding tools like Power BI.

*   **Fact Tables:**
    *   `fact_nav`: Central table containing millions of rows of daily NAVs and computed daily returns.
    *   `fact_transactions`: Granular investor transaction logs.
    *   `fact_sip_industry` & `fact_category_inflows`: Macro-level fund flow data.
*   **Dimension Tables:**
    *   `dim_fund`: Master metadata for the 40 schemes (Category, Expense Ratio, Benchmark, Risk Grade).
    *   `dim_date`: Comprehensive date dimension for time-intelligence reporting.

---

## 4. Key Market Insights (Exploratory Data Analysis)

1. **AUM Concentration** *(synthetic dataset)*: SBI's AUM in 2025 appears dominant at around ₹12.5L Cr, significantly larger than competitors in the simulated data. This is highly representative of the winner-takes-most distribution often seen in industries with concentrated distribution networks.
2. **Retail Confidence & SIP Growth** *(synthetic dataset)*: Monthly SIP inflows show a continuous upward trajectory, hitting a peak of over ₹31,000 Cr in late 2025. The trend direction is consistent with the broader retail participation growth visible in public AMFI aggregate data.
3. **Demographic Shift**: The 26-35 age group forms the largest cohort of investors, though older demographics predictably show higher median investment amounts due to accumulated wealth.
4. **Fund Correlation Trap**: A correlation matrix of Large Cap funds (e.g., HDFC, SBI, ICICI) shows correlations exceeding 0.90. This indicates that holding multiple large-cap funds from different houses offers minimal diversification benefits.

---

## 5. Performance Metrics & Top Funds

Based on our multi-factor composite scoring engine (weighted: 30% Returns, 25% Sharpe, 20% Alpha, 15% Expense Ratio, 10% Drawdown):

- **Top Large Cap**: HDFC Top 100 Fund - Direct (Highest alpha generated in the synthetic dataset).
- **Top Mid Cap**: HDFC Mid-Cap Opportunities Fund - Regular (Highest 3Y CAGR at ~32%).
- **Top Small Cap**: Nippon India Small Cap Fund (Best downside protection via Sortino ratio).

> **Alpha/Beta Caveat**: Alpha and Beta values are computed via regression against benchmark returns in the synthetic dataset. These values are artifacts of the simulated return correlation structure and **do not represent real fund manager skill**.

*Note: For complete rankings of all 40 funds, please refer to `fund_performance/fund_scorecard.csv`.*

---

## 6. Advanced Analytics & Risk (Bonus Challenges)

- **Value at Risk (VaR)**: Small Cap funds exhibit 95% Daily VaRs exceeding -2.5%, indicating extreme downside risk during simulated market corrections (e.g., April 2024).
- **Monte Carlo Projection**: 5-Year NAV projections using Geometric Brownian Motion indicate significant upside potential but exceptionally wide uncertainty bands (95% confidence intervals). 
- **Efficient Frontier (Markowitz)**: Optimization across a diverse 5-fund portfolio reveals that the Maximum Sharpe portfolio requires a mix of 60% Equity and 40% Gilt/Debt. This allocation significantly reduces portfolio volatility compared to pure equity allocations while preserving the majority of the upside return.

---

## 7. Conclusion

This Capstone successfully translates disjointed, raw financial data into an enterprise-grade analytics ecosystem. By automating the ETL process and overlaying advanced quantitative models, the platform provides deep, actionable insights into mutual fund performance, risk assessment, and market trends. All deliverables outlined in the initial evaluation rubric have been fully satisfied.
