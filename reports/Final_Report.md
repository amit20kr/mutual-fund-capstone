# Mutual fund analytics findings

The NAV snapshot was retrieved on 11 December 2026. It contains **68,979 validated observations for 21 direct-growth schemes**, with provider histories through 9 or 10 December depending on scheme. Each result below states its own analysis window. Findings are historical and specific to the funds and calendars sampled.

## REAL — Did active funds beat the index after fund expenses?

Active funds finished ahead in **76.3% of 1,824 fund-windows** ending from June 2017 through November 2026. The sample is 16 active schemes and 114 completed monthly endpoints. The large-cap subset, which most closely matches the Nifty 50 proxy, finished ahead in **69.5% of 456 fund-windows**. [Analysis queries 01–02](../sql/queries.sql)

The chart on **Findings** shows the fraction by style. Direct-growth NAV returns already reflect ongoing fund expenses. The Nifty 50 direct-growth index fund has its own expenses and tracking difference. Returns exclude investor taxes, exit loads and trading frictions. Windows overlap, the sample contains selected funds still available in the current provider catalog, and Nifty 50 is a broad yardstick for small and mid cap.

**Recommendation** Compare each active style against a style-matched index before using the historical win rates for manager selection.

## REAL — How much did SIP outcomes vary with entry timing?

On the **Findings** page, the box plot uses monthly contributions of ₹10,000 on shared fund calendar dates. The active-fund middle 50% of XIRRs was **10.4%–25.4%** across 1,824 three-year fund-windows and **15.9%–21.1%** across 464 ten-year fund-windows. Their latest completed November 2026 endpoint ranges were **3.1%–13.0%** and **12.5%–21.4%** respectively across the same 16 active funds. The three-year windows span 114 endpoints from June 2017. Ten-year windows span 29 endpoints from July 2024. The chart's two distributions reflect different historical periods as well as different holding horizons. [Analysis queries 03–04](../sql/queries.sql)

**Recommendation** Present rolling ranges and the number of eligible endpoints alongside recent point estimates.

## REAL — What do SIP flows and AMC AUM say about the industry?

Verified calendar-year SIP contributions rose from **₹149,437 crore in 2022** to **₹334,980 crore in 2025**, with **24.84%** growth in 2025. December averaged **9.45%** of its calendar year's contributions over the four observed years. That pattern can reflect within-year growth as well as seasonality. The top five houses accounted for **55.85%** of **₹8,100,941.12 crore** of sourced average AUM from 51 fund houses for October–December 2025. The AUM denominator excludes domestic fund-of-funds assets. The **Findings** and **Industry** pages show the flows, calendar pattern and concentration in one chart. [Analysis queries 05–09](../sql/queries.sql)

**Recommendation** Track matched-month annual growth alongside concentration and seek a longer history before treating calendar patterns as stable.

[AMFI monthly SIP contributions](https://www.amfiindia.com/mutual-fund) · [AMFI fund-house quarterly average AUM](https://portal.amfiindia.com/AUMReport_Rpt_Po.aspx?dtAUM=01-Oct-2025&qt=October+-+December+2025&rpt=fwise)

## SIMULATED — Method sandbox and appendix

Simulated fund ranks and investor analytics demonstrate methods. Query 10 is the Q1 sandbox control and displays unverified input-reported alpha separately from computed NAV comparisons. The Markowitz and bootstrap appendix explores sensitivity to the historical sample and modeling assumptions. The dashboard separates it from the findings.
