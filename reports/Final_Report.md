# Mutual fund analytics findings

The frozen NAV snapshot was retrieved on 11 December 2026. It contains **68,979 observations for 21 direct-growth schemes**, with provider histories through 9 or 10 December depending on scheme. Scheme names, codes and growth ISINs were reconciled to the provider roster. This is provider-sourced price history, not an independent price audit. All results are historical and specific to the selected surviving funds and available calendars.

## REAL — How did large-cap funds compare with Nifty 50 by endpoint year?

The primary benchmark comparison uses **four large-cap funds and 456 overlapping three-year fund-windows**, covering 114 monthly endpoints from June 2017 through November 2026. Q1 excludes the mid, small and flexi cap styles because this snapshot has no style-matched benchmark for them. [Queries 01–02](../sql/queries.sql)

| Endpoint year | Fund-windows | Share ahead of UTI before tie rule | Windows with all four tracker peers | Ahead / tie / behind after tie rule |
| --- | ---: | ---: | ---: | --- |
| 2017 (Jun–Dec) | 28 | 100.0% | 0 | N/A |
| 2018 | 48 | 87.5% | 0 | N/A |
| 2019 | 48 | 41.7% | 0 | N/A |
| 2020 | 48 | 4.2% | 0 | N/A |
| 2021 | 48 | 16.7% | 0 | N/A |
| 2022 | 48 | 62.5% | 0 | N/A |
| 2023 | 48 | 100.0% | 0 | N/A |
| 2024 | 48 | 97.9% | 4 (Dec only) | 100% / 0% / 0% |
| 2025 | 48 | 100.0% | 48 | 100% / 0% / 0% |
| 2026 (Jan–Nov) | 44 | 100.0% | 44 | 100% / 0% / 0% |

**Tracking rule.** For each exact start/end pair, compute the three-year CAGR of the Nippon, HDFC, SBI and Axis Nifty 50 index funds. The tie band around the UTI proxy is the largest absolute peer-minus-UTI CAGR gap. An active fund is ahead above that band, tied inside it including its boundaries, and behind below the negative band. This symmetric observed envelope is not a tracking-error statistic or significance threshold. All four peers must have both observations. Axis starts on 8 December 2021, so the full band first becomes available at December 2024. Earlier outcomes are N/A after the tie rule. The 96 evaluable fund-windows all finish ahead, but they cover only 24 recent, overlapping endpoints.

**Interpretation.** Endpoint-year results vary sharply. The 114 monthly endpoints span about three three-year horizon lengths. This is an overlap warning, not a claim of three statistically independent observations or an estimated effective sample size. Four funds share market exposures too. The common research calendar starts in June 2014 because the cohort also supports the SIP analysis. The sample consists of selected funds still in the provider catalog. Nifty 50 is a large-cap yardstick, not necessarily each scheme's mandated benchmark. These results do not establish manager skill or describe all large-cap funds.

Direct-growth NAV returns reflect ongoing expenses of both the funds and the proxy. Investor taxes, exit loads and implementation costs are excluded. **Recommendation** Use the annual breakdown and coverage limitations when discussing historical performance. Do not use a pooled all-style win rate for manager selection.

## REAL — How did SIP outcomes vary on matched endpoint months?

Both distributions now contain **464 fund-windows**, using the **same 16 active funds and 29 endpoint months**, July 2024 through November 2026. Query 03 pairs each scheme/month with its other horizon, and query 04 verifies 116 fund-windows per horizon in each category. The broader stored sample has 1,824 three-year and 464 ten-year active-fund windows. Only the paired subset enters the comparison. [Queries 03–04](../sql/queries.sql)

| Category | Three-year middle 50% XIRR | Ten-year middle 50% XIRR | Windows per horizon |
| --- | ---: | ---: | ---: |
| Large cap | 7.24%–19.16% | 14.25%–16.98% | 116 |
| Mid cap | 13.23%–25.46% | 18.82%–21.56% | 116 |
| Small cap | 9.70%–22.28% | 19.72%–23.47% | 116 |
| Flexi cap | 9.14%–21.78% | 14.42%–19.62% | 116 |

The model invests ₹10,000 monthly on **shared NAV observation dates**, using the next shared observation at or after each scheduled contribution. A shared observation can be on a weekend, including 31 March 2024. The terminal value is converted to annualized XIRR using actual days and a 365-day year. The CAGR comparison uses 365.25 days. Neither calendar is presented as an exchange-session calendar.

**Interpretation.** Matching endpoints removes the unequal endpoint-period composition. Three- and ten-year investments still start in different periods, and their windows overlap. Each box combines four funds and 29 endpoints. The spread reflects fund differences, market history and holding horizon together, rather than isolating an entry-timing effect. **Recommendation** Present category-specific ranges with the eligible endpoints and cash-flow assumptions.

## REAL — How did SIP flows change, and how concentrated was AUM in Q4 2025?

Calendar-year SIP contributions rose from **₹149,437 crore in 2022** to **₹334,980 crore in 2025**, with **24.84%** growth in 2025. Forty of the original 48 monthly values matched the dated AMFI source. Eight were corrected, yielding **48/48 after correction** at ₹0 crore tolerance. The [correction log](../data/reference/sip_correction_log.csv) retains the original and corrected amounts.

The top five houses accounted for **55.85%** of **₹8,100,941.12 crore** of average AUM from **51 numeric fund-house rows** for October–December 2025. The source also lists one house without a reported numeric value. HHI is **796.22** on a 0–10,000 scale, computed from the same full sourced denominator. Domestic fund-of-funds assets are excluded. This is one quarter's cross-section and cannot show concentration changes. [Queries 05–09](../sql/queries.sql)

Query 07 and the dashboard show same-quarter annual growth in SIP contributions. The old month-share chart has been removed because a rising series can produce larger late-year shares without seasonality. **Recommendation** Describe matched-period flow growth and label AUM concentration by its quarter. No seasonality claim is made.

[AMFI monthly SIP contributions](https://www.amfiindia.com/mutual-fund) · [AMFI fund-house quarterly average AUM](https://portal.amfiindia.com/AUMReport_Rpt_Po.aspx?dtAUM=01-Oct-2025&qt=October+-+December+2025&rpt=fwise)

## SIMULATED — Method sandbox and appendix

The 40 simulated fund identities, 46,000 synthetic NAV rows and 32,778 synthetic transactions are method exercises. They are not the real-data study or résumé headline. The scorecard labels full-sample growth **CAGR since sample start**, because the first supplied NAV is not the fund launch date. Query 10 displays unverified input-reported alpha in the sandbox. Legacy Data Trust diagnostics describe those old inputs and do not grade the corrected REAL data. Markowitz and bootstrap charts remain optional in-sample method demonstrations. The Power BI deliverable is retired.
