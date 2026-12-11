-- 1. Top 5 fund houses by AUM (latest quarter)
SELECT fund_house, sum(aum_crore) as total_aum
FROM fact_aum
WHERE aum_date = (SELECT max(aum_date) FROM fact_aum)
GROUP BY fund_house
ORDER BY total_aum DESC
LIMIT 5;

-- 2. Average monthly NAV per fund (2024)
SELECT amfi_code, strftime('%m', nav_date) as month, AVG(nav) as avg_nav
FROM fact_nav
WHERE strftime('%Y', nav_date) = '2024'
GROUP BY amfi_code, month
ORDER BY amfi_code, month;

-- 3. SIP inflow year-on-year growth (using fact_sip_industry)
WITH yearly_sip AS (
    SELECT substr(month, 1, 4) as year, sum(sip_inflow_crore) as total_sip
    FROM fact_sip_industry
    GROUP BY year
)
SELECT year, total_sip, 
       (total_sip - lag(total_sip) OVER (ORDER BY year)) / lag(total_sip) OVER (ORDER BY year) * 100 as yoy_growth_pct
FROM yearly_sip;

-- 4. Total SIP amount by city_tier (using fact_transactions)
SELECT city_tier, sum(amount) as total_amount
FROM fact_transactions
WHERE transaction_type = 'Sip'
GROUP BY city_tier;

-- 5. Funds with expense_ratio < 1%
SELECT amfi_code, scheme_name, expense_ratio_pct
FROM dim_fund
WHERE expense_ratio_pct < 1.0
ORDER BY expense_ratio_pct ASC;

-- 6. Best funds by 3-year return per category
SELECT category, amfi_code, return_3yr_pct
FROM (
    SELECT f.category, p.amfi_code, p.return_3yr_pct,
           RANK() OVER(PARTITION BY f.category ORDER BY p.return_3yr_pct DESC) as rank
    FROM fact_performance p
    JOIN dim_fund f ON p.amfi_code = f.amfi_code
)
WHERE rank = 1;

-- 7. T30 vs B30 SIP behaviour comparison
SELECT city_tier, COUNT(tx_id) as total_sips, AVG(amount) as avg_sip_amount
FROM fact_transactions
WHERE transaction_type = 'Sip'
GROUP BY city_tier;

-- 8. Top 5 most volatile funds (using standard deviation of daily returns)
-- Note: SQLite doesn't have a built-in STDEV function, so we simulate variance
SELECT amfi_code, 
       AVG(daily_return * daily_return) - (AVG(daily_return) * AVG(daily_return)) as variance
FROM fact_nav
GROUP BY amfi_code
ORDER BY variance DESC
LIMIT 5;

-- 9. Number of active SIP accounts vs inflows (Correlation proxy)
SELECT month, sip_inflow_crore, active_sip_accounts_crore
FROM fact_sip_industry
ORDER BY month DESC
LIMIT 12;

-- 10. Positive input-reported performance alpha (unverified methodology)
SELECT f.scheme_name, p.alpha AS input_reported_alpha, p.beta AS input_reported_beta
FROM fact_performance p
JOIN dim_fund f ON p.amfi_code = f.amfi_code
WHERE p.alpha > 0
ORDER BY p.alpha DESC;
