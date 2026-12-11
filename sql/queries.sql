-- 01. Q1: REAL rolling 3Y active returns versus the Nifty 50 direct-growth proxy by style
SELECT s.category, COUNT(DISTINCT w.amfi_code) AS funds, COUNT(*) AS fund_windows,
       MIN(w.window_end) AS first_end, MAX(w.window_end) AS last_end,
       AVG(w.fund_cagr) AS mean_fund_cagr, AVG(w.benchmark_cagr) AS mean_proxy_cagr,
       AVG(w.excess_cagr) AS mean_excess_cagr, AVG(w.excess_cagr > 0) AS share_ahead
FROM real_active_window w JOIN real_scheme s USING (amfi_code)
GROUP BY s.category ORDER BY s.category;

-- 02. Q1: REAL matched rolling 3Y excess returns by fund
SELECT s.fund, s.category, COUNT(*) AS windows, AVG(w.excess_cagr) AS mean_excess_cagr,
       AVG(w.excess_cagr > 0) AS share_ahead
FROM real_active_window w JOIN real_scheme s USING (amfi_code)
GROUP BY w.amfi_code, s.fund, s.category ORDER BY s.category, s.fund;

-- 03. Q2: REAL rolling monthly-end SIP XIRR observations
SELECT s.fund, s.category, s.is_benchmark, w.window_end, w.years, w.sip_xirr
FROM real_sip_window w JOIN real_scheme s USING (amfi_code)
ORDER BY w.years, w.window_end, s.amfi_code;

-- 04. Q2: REAL supporting sample sizes and ranges by horizon and category
SELECT w.years, s.category, COUNT(DISTINCT w.amfi_code) AS funds, COUNT(*) AS fund_windows,
       MIN(w.window_end) AS first_end, MAX(w.window_end) AS last_end,
       MIN(w.sip_xirr) AS min_xirr, AVG(w.sip_xirr) AS mean_xirr, MAX(w.sip_xirr) AS max_xirr
FROM real_sip_window w JOIN real_scheme s USING (amfi_code)
GROUP BY w.years, s.category ORDER BY w.years, s.category;

-- 05. Q3: REAL monthly AMFI contributions and same-month prior-year change
SELECT m.month, m.sip_inflow_crore,
       100.0 * (m.sip_inflow_crore / p.sip_inflow_crore - 1) AS yoy_growth_pct
FROM fact_sip_industry m
LEFT JOIN fact_sip_industry p ON p.month = strftime('%Y-%m', m.month || '-01', '-1 year')
ORDER BY m.month;

-- 06. Q3: REAL calendar-year contributions and growth for complete years
WITH annual AS (
    SELECT substr(month, 1, 4) AS year, SUM(sip_inflow_crore) AS contribution_crore
    FROM fact_sip_industry GROUP BY substr(month, 1, 4) HAVING COUNT(*) = 12
)
SELECT year, contribution_crore,
       100.0 * (contribution_crore / LAG(contribution_crore) OVER (ORDER BY year) - 1) AS yoy_growth_pct
FROM annual ORDER BY year;

-- 07. Q3: REAL average monthly share of its calendar year, reducing the level trend
WITH annual AS (
    SELECT substr(month, 1, 4) AS year, SUM(sip_inflow_crore) AS total
    FROM fact_sip_industry GROUP BY substr(month, 1, 4) HAVING COUNT(*) = 12
)
SELECT substr(m.month, 6, 2) AS calendar_month, COUNT(*) AS years,
       AVG(100.0 * m.sip_inflow_crore / a.total) AS average_share_pct
FROM fact_sip_industry m JOIN annual a ON substr(m.month, 1, 4) = a.year
GROUP BY substr(m.month, 6, 2) ORDER BY calendar_month;

-- 08. Q3: REAL top five source-matched fund houses by quarter-average AUM
SELECT fund_house, aum_crore, aum_date
FROM fact_aum WHERE source = 'AMFI' AND aum_date = (SELECT MAX(aum_date) FROM fact_aum WHERE source = 'AMFI')
ORDER BY aum_crore DESC LIMIT 5;

-- 09. Q3: REAL top-five share and HHI using the full sourced cross-section
WITH ranked AS (
    SELECT aum_crore, ROW_NUMBER() OVER (ORDER BY aum_crore DESC, fund_house) AS rank
    FROM fact_aum
    WHERE source = 'AMFI' AND aum_date = (SELECT MAX(aum_date) FROM fact_aum WHERE source = 'AMFI')
)
SELECT COUNT(*) AS fund_houses, SUM(aum_crore) AS sourced_total_crore,
       100.0 * SUM(CASE WHEN rank <= 5 THEN aum_crore ELSE 0 END) / SUM(aum_crore) AS top_5_share_pct,
       10000.0 * SUM(aum_crore * aum_crore) / (SUM(aum_crore) * SUM(aum_crore)) AS hhi
FROM ranked;

-- 10. Q1 sandbox control: SIMULATED source-reported alpha with unverified units and method
SELECT f.scheme_name, p.alpha AS input_reported_alpha, p.beta AS input_reported_beta
FROM fact_performance p JOIN dim_fund f ON p.amfi_code = f.amfi_code
WHERE p.alpha > 0 ORDER BY p.alpha DESC;
