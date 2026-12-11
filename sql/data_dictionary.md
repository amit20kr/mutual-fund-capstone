# Database Data Dictionary

This document describes the star schema design for the Mutual Fund Analytics database (`mf_analytics.db`).

## Dimension Tables

### `dim_fund`
Master data for all mutual fund schemes tracked in the platform.
* `amfi_code` (INTEGER, Primary Key): Unique identifier provided by AMFI.
* `fund_house` (TEXT): Name of the Asset Management Company (e.g., SBI Mutual Fund).
* `scheme_name` (TEXT): Full name of the mutual fund scheme.
* `category` (TEXT): Broad classification (e.g., Equity, Debt).
* `sub_category` (TEXT): Specific classification (e.g., Large Cap, Liquid).
* `plan` (TEXT): Regular or Direct plan.
* `launch_date` (TEXT): YYYY-MM-DD date when the fund was launched.
* `benchmark` (TEXT): The benchmark index the fund is compared against.
* `expense_ratio_pct` (REAL): Annual fee charged by the AMC, expressed as a percentage.
* `exit_load_pct` (REAL): Penalty for early withdrawal.
* `min_sip_amount` (INTEGER): Minimum amount required for a SIP.
* `min_lumpsum_amount` (INTEGER): Minimum amount required for a lumpsum investment.
* `fund_manager` (TEXT): Name of the primary fund manager.
* `risk_category` (TEXT): Risk level (e.g., Moderate, Very High).
* `sebi_category_code` (TEXT): SEBI standard classification code.

### `dim_date`
Date dimension table to support time-series analysis and dashboard filtering.
* `date_id` (TEXT, Primary Key): Date in YYYY-MM-DD format.
* `year` (INTEGER): 4-digit year.
* `month` (INTEGER): Month number (1-12).
* `quarter` (INTEGER): Quarter number (1-4).
* `is_weekday` (INTEGER): 1 if Mon-Fri, 0 if Sat-Sun.

## Fact Tables

### `fact_nav`
Daily Net Asset Value (NAV) history for all schemes. Reindexed to business days.
* `amfi_code` (INTEGER, Foreign Key): References `dim_fund`.
* `nav_date` (TEXT, Foreign Key): References `dim_date`.
* `nav` (REAL): Net Asset Value on the given date.
* `daily_return` (REAL): Day-over-day change in NAV as a decimal fraction.

### `fact_transactions`
Individual investor transactions (SIPs, Lumpsums, Redemptions).
* `tx_id` (TEXT, Primary Key): Unique transaction identifier.
* `investor_id` (TEXT): Encrypted/hashed investor identifier.
* `amfi_code` (INTEGER, Foreign Key): References `dim_fund`.
* `transaction_type` (TEXT): Type of transaction (Sip, Lumpsum, Redemption).
* `amount` (REAL): Transaction amount in INR.
* `city_tier` (TEXT): Classification of investor location (T30 = Top 30, B30 = Beyond 30).
* `tx_date` (TEXT, Foreign Key): References `dim_date`.

### `fact_performance`
Calculated risk-return metrics for each scheme.
* `amfi_code` (INTEGER, Primary Key, Foreign Key): References `dim_fund`.
* `return_1yr_pct` / `return_3yr_pct` / `return_5yr_pct` (REAL): 1, 3 and 5-year annualised return, in percent.
* `benchmark_3yr_pct` (REAL): Benchmark 3-year return, in percent.
* `alpha` (REAL): Excess return relative to the benchmark.
* `beta` (REAL): Volatility relative to the benchmark.
* `sharpe_ratio`, `sortino_ratio` (REAL): Risk-adjusted return measures.
* `std_dev_ann_pct` (REAL): Annualised standard deviation, in percent.
* `max_drawdown_pct` (REAL): Maximum observed loss from a peak to a trough, in percent (negative number).
* `aum_crore`, `expense_ratio_pct`, `morningstar_rating`, `risk_grade`: Scheme size, cost and rating attributes.

### `fact_portfolio`
Top holdings for each mutual fund scheme.
* `amfi_code` (INTEGER, Foreign Key): References `dim_fund`.
* `stock_symbol` (TEXT): NSE/BSE ticker symbol of the holding.
* `weight_pct` (REAL): Percentage of the fund's total AUM invested in this stock.
* `sector` (TEXT): Industry sector of the stock (e.g., Financial Services, IT).

### `fact_aum`
Assets Under Management tracked at the AMC level.
* `fund_house` (TEXT): Name of the AMC.
* `aum_date` (TEXT, Foreign Key): References `dim_date`.
* `aum_crore` (REAL): Total AUM in crores (INR).

### `fact_sip_industry`
Macro-level industry data regarding SIP inflows.
* `month` (TEXT, Primary Key): Month string (e.g., '2025-12').
* `sip_inflow_crore` (REAL): Total SIP inflow into the industry for the month.
* `active_sip_accounts_crore` (REAL): Total number of active SIP accounts in crores.

### `fact_category_inflows`
Net inflows segmented by broad mutual fund categories.
* `month` (TEXT): Month string (e.g., '2025-12').
* `category` (TEXT): Fund category (e.g., Equity, Debt).
* `net_inflow_crore` (REAL): Net cash flow in crores.

### `fact_benchmark`
Daily price history for major stock indices.
* `benchmark_date` (TEXT, Foreign Key): References `dim_date`.
* `index_name` (TEXT): Name of the index (e.g., NIFTY50, NIFTY100, CRISIL_LIQUID).
* `close_value` (REAL): Closing value of the index.

## REAL source boundary

The ten statements in queries.sql map to active versus index (01, 02, 10), SIP timing (03, 04), and AMFI industry flows and concentration (05–09). Query 10 is a SIMULATED diagnostic using unverified input-reported performance fields.

* fact_nav has a source of REAL or SIMULATED. Its key is scheme code, NAV date and source. Generated foreign-key fields constrain simulated identities to dim_fund and real identities to real_scheme.
* real_scheme stores the verified growth ISIN, source URL, category, retrieval date and benchmark flag. The benchmark is UTI Nifty 50 Index Fund Direct Growth.
* real_active_window stores matched three-year CAGRs for each active scheme and completed month-end. real_sip_window stores the XIRR at three or ten years per scheme and completed month-end. Both use the active cohort and proxy's shared calendar. Returns are decimal fractions.
* fact_aum rows marked AMFI represent the official quarter-average fund-house AUM cross-section. Rows marked SANDBOX preserve the original input. Source and retrieval date accompany the AMFI records.
