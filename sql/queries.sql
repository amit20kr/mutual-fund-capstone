-- 01. Q1: REAL large-cap comparisons by endpoint year, with four-index-fund tie band
-- NULL band means incomplete peer coverage, never a zero-width band
SELECT substr(w.window_end, 1, 4) AS endpoint_year, s.category,
       COUNT(DISTINCT w.amfi_code) AS funds, COUNT(DISTINCT w.window_end) AS endpoints,
       COUNT(*) AS fund_windows, MIN(w.window_end) AS first_end, MAX(w.window_end) AS last_end,
       AVG(w.excess_cagr > 0) AS unadjusted_share_ahead,
       COUNT(w.tracking_band) AS band_eligible_windows,
       AVG(CASE WHEN w.tracking_band IS NOT NULL THEN w.excess_cagr > w.tracking_band END) AS share_ahead,
       AVG(CASE WHEN w.tracking_band IS NOT NULL THEN ABS(w.excess_cagr) <= w.tracking_band END) AS share_tied,
       AVG(CASE WHEN w.tracking_band IS NOT NULL THEN w.excess_cagr < -w.tracking_band END) AS share_behind
FROM real_active_window w JOIN real_scheme s USING (amfi_code)
WHERE s.category = 'Large cap'
GROUP BY endpoint_year, s.category ORDER BY endpoint_year;

-- 02. Q1: REAL large-cap audit trail, same dates for UTI and all available tracker peers
SELECT s.fund, s.category, w.window_start, w.window_end, w.fund_cagr,
       w.benchmark_cagr, w.excess_cagr, w.tracking_peer_count, w.tracking_band,
       CASE WHEN w.tracking_band IS NULL THEN 'N/A'
            WHEN w.excess_cagr > w.tracking_band THEN 'Ahead'
            WHEN w.excess_cagr < -w.tracking_band THEN 'Behind'
            ELSE 'Tie' END AS outcome
FROM real_active_window w JOIN real_scheme s USING (amfi_code)
WHERE s.category = 'Large cap'
ORDER BY w.window_end, s.fund;

-- 03. Q2: REAL paired SIP horizons, identical scheme and endpoint for both horizons
SELECT s.fund, s.category, w.amfi_code, w.window_end, w.years, w.sip_xirr
FROM real_sip_window w JOIN real_scheme s USING (amfi_code)
WHERE s.category <> 'Index' AND EXISTS (
    SELECT 1 FROM real_sip_window paired
    WHERE paired.amfi_code = w.amfi_code AND paired.window_end = w.window_end
          AND paired.years = CASE w.years WHEN 3 THEN 10 ELSE 3 END
)
ORDER BY s.category, w.years, w.window_end, s.amfi_code;

-- 04. Q2: REAL paired sample counts and ranges by horizon and category
SELECT w.years, s.category, COUNT(DISTINCT w.amfi_code) AS funds,
       COUNT(DISTINCT w.window_end) AS endpoints, COUNT(*) AS fund_windows,
       MIN(w.window_end) AS first_end, MAX(w.window_end) AS last_end,
       MIN(w.sip_xirr) AS min_xirr, AVG(w.sip_xirr) AS mean_xirr, MAX(w.sip_xirr) AS max_xirr
FROM real_sip_window w JOIN real_scheme s USING (amfi_code)
WHERE s.category <> 'Index' AND EXISTS (
    SELECT 1 FROM real_sip_window paired
    WHERE paired.amfi_code = w.amfi_code AND paired.window_end = w.window_end
          AND paired.years = CASE w.years WHEN 3 THEN 10 ELSE 3 END
)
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

-- 07. Q3: REAL same-quarter prior-year contribution growth, no seasonality claim
WITH quarterly AS (
    SELECT substr(month, 1, 4) AS year,
           CAST((CAST(substr(month, 6, 2) AS INTEGER) - 1) / 3 AS INTEGER) + 1 AS quarter,
           SUM(sip_inflow_crore) AS contribution_crore
    FROM fact_sip_industry GROUP BY year, quarter HAVING COUNT(*) = 3
)
SELECT m.year || '-Q' || m.quarter AS quarter, m.contribution_crore,
       100.0 * (m.contribution_crore / p.contribution_crore - 1) AS yoy_growth_pct
FROM quarterly m LEFT JOIN quarterly p ON CAST(p.year AS INTEGER) = CAST(m.year AS INTEGER) - 1
                                        AND p.quarter = m.quarter
ORDER BY m.year, m.quarter;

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
