# Mutual Fund Analytics: Project Final Report

**Updated:** October 2026  
**Scope:** 40 simulated fund schemes in the main warehouse, plus 5 real funds in the Real Funds Lab  
**Author:** Amit Kumar

> **Data disclosure.** Fund-level NAVs, benchmark indices and investor transactions in the main database are **simulated**, so their return, risk and ranking metrics **do not represent actual fund performance**. Industry tables (monthly SIP inflows, fund-house AUM) **match published AMFI figures**. The Real Funds Lab (Section 6) repeats the analytics on **real NAVs from mfapi.in**. The data was validated with an automated script: `reports/Data_Realism_Report.md`.

---

## 1. Executive Summary

The project builds an end-to-end analytics pipeline: raw files, a Python ETL, a star-schema SQLite database, SQL analysis, performance and risk metrics, and Power BI and Streamlit dashboards.

It then does something most coursework skips: it **tests its own data**. Eleven automated checks compare the project data with AMFI figures and real fund NAVs. Industry tables pass; the simulated fund-level series fail on every market-realism test (Section 2). Because of that finding the report separates what is a **method demonstration** (simulated layer) from what is a **defensible result** (real layer):

- **Pipeline and warehouse:** automated cleaning of 10 datasets and a star schema with 2 dimension and 8 fact tables.
- **Metrics engine:** single source of truth for CAGR, Sharpe, Sortino, Alpha/Beta, VaR/CVaR and a weighted fund score, reconciled against a reference scorecard.
- **Validation layer:** AMFI code audit, 11 realism checks, and a Data Trust page in the app.
- **Real Funds Lab:** scorecard, SIP XIRR, rolling returns, correlation, Markowitz frontier and Monte Carlo SIP projection on real NAVs, including a logged data-quality fix for a 100x NAV unit break.

---

## 2. Data Provenance and Validation

| Dataset | Status | Evidence |
| :--- | :--- | :--- |
| Monthly SIP inflows | Real (matches AMFI) | 0 Cr gap on 9 checked months (e.g. Dec 2025: Rs 31,002 Cr) |
| AUM by fund house | Real (matches AMFI) | Top-5 AMCs within 1.2% of AMFI Dec 2025 averages |
| NAV history (40 funds) | Simulated | See table below |
| Benchmark indices | Simulated | Nifty 50 ends at 18,518 on 29-May-2026 vs actual 23,548 (-21%) |
| Investor transactions | Simulated | Only 9% of SIP gaps are 25-35 days; median gap 60 days |
| Live-fetched NAV files (6 schemes) | Real (mfapi.in) | 5 of 6 AMFI codes belonged to different funds than first labelled; corrected |

**How the simulated NAVs differ from real funds** (real = 4 verified equity funds from mfapi.in):

| Test | Simulated | Real / expected |
| :--- | :--- | :--- |
| Fund vs own benchmark correlation | -0.002 | 0.85 to 0.98 for diversified equity funds |
| Equity fund vs equity fund correlation | 0.001 | 0.73 to 0.89 (measured on the real funds) |
| Regular vs Direct plan of the same fund | 0.004 | about 1.00 |
| Return skew / excess kurtosis (mean per fund, since 2022) | +0.02 / -0.01 | -0.65 / +4.06 (real) |
| 4 Jun 2024 election-result crash (equity funds) | -0.03% | -6.62% (Nippon Large Cap) |
| NAV on market holidays | Yes (every weekday) | No |

Full table and reasoning: `reports/Data_Realism_Report.md` (regenerate with `python scripts/validate_data_realism.py`).

---

## 3. Methodology and Metric Definitions

The risk-free rate is **6.5% p.a.** throughout, as a proxy for the Indian 10-year government bond yield.

| Metric | Definition | Implementation |
| :--- | :--- | :--- |
| **CAGR** | Compound annual growth rate | `(Last_NAV / First_NAV) ^ (365.25 / Calendar_Days) - 1` |
| **Sharpe** | Return per unit of risk | `(mean daily return - Rf/252) x 252 / (daily std x sqrt(252))` |
| **Sortino** | Return per unit of downside risk | Same numerator; denominator is the downside deviation of returns below the daily risk-free rate (Real Funds Lab) |
| **Alpha / Beta** | Outperformance and market sensitivity | Regression of fund daily returns on a benchmark. Real funds use a Nifty 50 index fund as proxy (needs `fetch_real_funds.py`) |
| **VaR / CVaR (95%)** | Tail loss | Historical 5th percentile of daily returns; CVaR is the mean of returns at or below it |
| **SIP XIRR** | Money-weighted return of monthly investing | Rs 10,000 on the first NAV on/after the same day each month; terminal value at last NAV; solved with Brent's method |
| **Rolling 3Y CAGR** | Spread of outcomes for a 3-year holding | CAGR over every 3-year window ending on each date |

**Two conventions, by layer.** The Real Funds Lab (`scripts/real_fund_lab.py`) uses the definitions above. The simulated-data scorecard (`scripts/compute_metrics.py`, `notebooks/04_performance_analytics.ipynb`, `fund_performance/fund_scorecard.csv`) uses a compounded daily risk-free rate, the standard deviation of negative daily returns as the Sortino denominator, and the annualised regression intercept against NIFTY100 as alpha for every fund. `compute_metrics.py` reproduces `fund_scorecard.csv` exactly (difference 0.0 on Sharpe, Sortino, alpha, beta). Ratios from the two layers are not directly comparable.

---

## 4. Database Architecture (Star Schema)

- **Fact tables:** `fact_nav` (46,000 rows = 40 funds x 1,150 business days), `fact_transactions` (32,778 rows, 5,000 investors), `fact_performance`, `fact_portfolio`, `fact_aum`, `fact_sip_industry`, `fact_category_inflows`, `fact_benchmark`.
- **Dimension tables:** `dim_fund` (40 schemes with category, expense ratio, benchmark, risk grade) and `dim_date`.
- Ten analytical SQL queries use window functions (`LAG`, `RANK() OVER PARTITION BY`), CTEs and joins. See `sql/queries.sql` and `sql/data_dictionary.md`.

---

## 5. Market Insights

Findings backed by **real** data:

1. **AUM concentration:** SBI MF is the largest AMC at about Rs 12.5L Cr average AUM (Dec 2025), consistent with AMFI.
2. **Retail participation:** Monthly SIP inflows rose steadily to about Rs 31,000 Cr by Dec 2025, matching AMFI.

Findings from the **simulated** investor table (method demonstrations only): the 26-35 age group is the largest cohort and older cohorts have higher median ticket sizes. These describe the simulated population, not Indian investors.

> The earlier claim that large-cap funds show correlations above 0.90 is **not supported by the simulated NAVs** (they show about 0.00). It is true in real markets: the real equity funds in this project correlate at 0.73 to 0.89.

---

## 6. Real Funds Lab (real mfapi.in NAVs)

Five verified Direct-Growth schemes, history from 2013 to 24 Jun 2026: Nippon India Large Cap, Axis ELSS Tax Saver, quant Mid Cap, SBI Small Cap, HDFC Money Market. Source: `scripts/real_fund_lab.py` -> `fund_performance/real_funds_scorecard.csv` and `data/processed/real_*.csv`.

**Data-quality fix.** HDFC Money Market's NAV jumps 100x on 30 Aug 2015 (Rs 30.22 to Rs 3,023.47), a unit change rather than a return. Left in, it produces 26% volatility and a 10,740% return for 2015. The pipeline detects NAV breaks of 5x or more in a day, back-adjusts earlier NAVs by the nearest power of 10, and logs the change in `data/processed/real_nav_adjustments.csv`.

**Scorecard** (CAGR over trailing windows; Sharpe and volatility over full history):

| Fund | 3Y CAGR | 5Y CAGR | 10Y CAGR | Volatility | Sharpe | Max drawdown |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| quant Mid Cap | 17.7% | 18.0% | 18.4% | 15.4% | 0.69 | -33.4% |
| Nippon India Large Cap | 15.5% | 16.3% | 15.7% | 16.7% | 0.57 | -40.0% |
| SBI Small Cap | 14.6% | 15.5% | 19.7% | 15.2% | 1.12 | -40.3% |
| Axis ELSS Tax Saver | 11.7% | 8.4% | 13.0% | 15.3% | 0.63 | -33.5% |
| HDFC Money Market | 7.4% | 6.6% | 6.8% | 0.5% | 0.35 | -1.4% |

**What the real data shows**

- **A bad 3-year stretch is real.** Over every possible 3-year holding, Nippon Large Cap had a worst rolling CAGR of -5.9% and quant Mid Cap -5.5%; 8.6% (Nippon) and 9.9% (quant) of windows earned less than the 6.5% risk-free rate.
- **Recent SIP returns are modest.** A Rs 10,000 monthly SIP over the last 3 years returned an XIRR of only 6.5% to 8.8% in the equity funds; over 10 years it returned 11.8% (Axis ELSS) to 20.6% (quant Mid Cap). Window choice changes the story, which is why windows are always stated.
- **Equity funds move together; debt does not.** Equity pairs correlate at 0.73 to 0.89; the money market fund correlates at 0.07 to 0.11 with equity, which is where diversification comes from.
- **Tail risk:** real equity funds have daily VaR(95%) of -1.4% to -1.6% and CVaR of -2.3% to -2.5%, with fat-tailed returns.

---

## 7. Advanced Analytics (on real NAVs)

Code: `scripts/advanced_simulations.py` (reproducible, seed 42). Window: the last 5 years of common daily returns (Jun 2021 to Jun 2026).

**Efficient Frontier (Markowitz).** Long-only, fully invested, at most 40% in any one fund.

| Portfolio | Return (ann.) | Volatility | Sharpe |
| :--- | ---: | ---: | ---: |
| Max Sharpe | 12.5% | 8.4% | 0.71 |
| Min volatility | 10.6% | 7.9% | 0.53 |
| 60/40 equity/debt reference | 11.3% | 8.3% | 0.57 |

Max Sharpe holds 40% Nippon Large Cap, 40% money market, 12.6% quant Mid Cap, 7.4% SBI Small Cap and 0% Axis ELSS. The 40% money-market weight is the cap binding, not a discovery, and with only one debt fund the optimiser cannot hold more. The result is in-sample and sensitive to the 5-year window; treat it as a demonstration of method.

**Monte Carlo SIP projection.** Rs 10,000 per month for 10 years (Rs 12L invested), 10,000 paths, each month drawing a random 21-trading-day block of the portfolio's real returns.

| Portfolio | 5th pct | Median | 95th pct | P(corpus < invested) | P(corpus < 6.5% deposit-like Rs 16.9L) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| 100% equity (equal weight) | Rs 15.1L | Rs 24.4L | Rs 40.5L | 0.7% | 10.7% |
| 60/40 equity/debt | Rs 16.0L | Rs 21.3L | Rs 28.7L | 0.04% | 9.7% |

The 60/40 mix trades roughly Rs 3L of median outcome for a much narrower range. The window includes a strong mid/small-cap run, so the central values are optimistic; bootstrapping assumes the 2021-2026 return pattern repeats.

**SIP continuity (simulated transactions).** The old fixed 35-day rule flagged 97.8% of investors in notebook 05; on the full SIP table it flags 73.9%. Testing the assumption shows why: only 9% of consecutive SIP gaps are 25-35 days and the median gap is 60 days, so this table does not behave like monthly mandates. `scripts/sip_continuity_v2.py` instead uses each investor's own cadence on the 3,347 investors with at least 3 SIPs and flags 26.7%. Treat the number as a method demonstration.

---

## 8. Limitations

- Simulated fund-level series: scores, rankings, Alpha/Beta and VaR from them are demonstrations of method.
- Real Funds Lab has 5 funds; beta/alpha need a Nifty 50 proxy (`scripts/fetch_real_funds.py`, which could not be tested against the live API in the build environment).
- Sharpe and volatility use full history, CAGR uses trailing windows, so the columns are not on the same window.
- Markowitz is in-sample; Monte Carlo assumes stationarity.
- The Power BI file and notebooks 03 to 05 were built on the simulated tables.
- `email_report.py` generates a preview and does not send mail.

## 9. Conclusion

The project delivers a working analytics pipeline and, more importantly, evidence about its own reliability. The simulated layer demonstrates method; the validation layer and Real Funds Lab show how the same methods behave on real data and what changes: correlations, fat tails, drawdowns, and honest uncertainty in SIP outcomes.
