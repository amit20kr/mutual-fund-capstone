# Interview Guide: Mutual Fund Analytics Project

## 1. The one idea your story is built on

> "I built an end-to-end analytics pipeline. Then I **audited my own data** against real sources, found where it breaks, and rebuilt the key analytics on real NAVs."

Do not try to make simulated data look real. One question ("why is beta zero?") collapses that story. Saying it yourself in the first 30 seconds turns the weakness into proof of judgment, and you now have real-data work to point to.

**Three rules**
1. Say "simulated" yourself, early, in one calm sentence.
2. Every number you quote must be tagged in your head: **real** (AMFI tables, Real Funds Lab) or **method demo** (simulated warehouse).
3. Spend most of the time on what is yours: ETL, schema, metric code, validation, real-data analytics.

---

## 2. 30-second pitch (memorise)

"I built a mutual fund analytics project: a Python ETL into a star-schema database, SQL analysis, a metrics engine, and Power BI and Streamlit dashboards. The warehouse fund data was provided as simulated, so I wrote 11 automated checks against AMFI figures and real NAVs. The industry tables are real; the simulated NAVs fail every market-realism test. So I added a Real Funds Lab that runs scorecards, SIP XIRR, rolling returns, an efficient frontier and a Monte Carlo SIP projection on real mfapi.in NAVs."

*(Say "provided" only if the capstone really supplied the files; your notebook 01 says "10 provided CSV datasets".)*

## 3. Two-minute version (four beats)

1. **Problem:** turn raw fund, NAV, SIP and investor files into something an analyst can query and decide from.
2. **Built:** pipeline -> star schema -> 10 SQL queries (window functions, CTEs) -> metrics engine with a reconciliation check -> dashboards.
3. **Checked:** SIP inflows match AMFI to the crore and AUM is within 1.2%, but simulated NAVs have ~0 correlation with their own benchmark and fell 0.03% on a day real funds fell 6.6%. Five of six AMFI codes I first used belonged to other funds.
4. **Fixed and extended:** corrected labels, rewrote report claims, added the Data Trust and Real Funds Lab pages, and built the analytics that make sense only on real data.

---

## 4. The question you must be ready for

**"So is this data fake?"**

> "The warehouse fund-level data is simulated, and I can show you exactly how. The industry tables, SIP inflows and AUM, match AMFI. For fund NAVs I compared against real funds: real returns have fat tails, with excess kurtosis around 4, correlate 0.73 to 0.89 across equity funds, and fall on crash days. The simulated ones do none of that. So I treat scores and rankings there as demonstrations of method, and I ran the real analytics on real NAVs."

**"Then what's the point of the simulated part?"** "The pipeline, schema, metric definitions and checks are identical on real data. Swapping the source is a config change, and the validation script would tell me at once if the new data were wrong."

**"Why didn't you use real data throughout?"** Answer truthfully: time and scope. Then: "I built the validation to make that swap safe, and the Real Funds Lab shows the same methods on real NAVs."

---

## 5. Claim / do not claim

| Safe to claim | Do NOT claim |
|---|---|
| ETL pipeline, 2 dimension + 8 fact tables, 10 SQL queries | "Generated alpha" or "found the best funds" from the simulated scorecard |
| Metrics engine (CAGR, Sharpe, Sortino, drawdown, VaR/CVaR) reconciled to a reference | "Large-cap funds are 0.9 correlated" **from the simulated data** (say it from the real funds: 0.73 to 0.89) |
| 11-check validation; caught mislabelled AMFI codes; caught a 100x NAV unit break | Any investor insight from the simulated transactions as if real |
| Real-data SIP XIRR, rolling returns, efficient frontier, Monte Carlo | "Live data feeds the dashboard" (live NAVs are separate from the warehouse DB) |
| 6-page Streamlit app including Data Trust and Real Funds Lab | "Automated email reports" (preview only) |
| Power BI dashboard (state that it sits on the simulated tables) | Beta/alpha on real funds unless you have run `fetch_real_funds.py` |

---

## 6. Demo order (5 minutes)

1. **README:** project layers and provenance table.
2. **Streamlit -> Data Trust:** real vs simulated histogram and the crash-day table. Your strongest moment.
3. **Streamlit -> Real Funds Lab:** scorecard, SIP vs lump-sum, frontier, Monte Carlo, data-quality log.
4. **`etl_pipeline.py` and `queries.sql`:** two-stage ETL, `LAG` and `RANK` queries.
5. **`real_fund_lab.py`:** `adjust_unit_changes` and `sip_xirr`, the two functions that show analyst judgment.

---

## 7. Likely questions and answers

**Why a star schema?** Facts (NAV, transactions) are large and change often; dimensions (fund, date) describe them. Joins are simple, dashboards are fast, and slicing needs no restructuring.

**How did you handle missing days?** Reindexed to business days and forward-filled in the warehouse. Limitation: it puts a NAV on market holidays, which real funds don't have. In the real-data lab I use the funds' own dates and never fill.

**Why 252 for Sharpe but 365.25 for CAGR?** Sharpe works on trading-day returns, so I annualise with 252. CAGR is calendar-time growth, so I use elapsed calendar days.

**What was the data-quality issue you found?** HDFC Money Market's NAV jumps 100x on 30 Aug 2015 (Rs 30.22 to Rs 3,023.47): a unit change, not a return. Left in, it shows 26% volatility and a 10,740% return for 2015. I detect one-day breaks of 5x or more, back-adjust earlier NAVs by the nearest power of 10, and log the change.

**What does a SIP XIRR tell you that CAGR doesn't?** XIRR weights each instalment by when the money went in. On real funds, a Rs 10,000 monthly SIP over the last 3 years returned only 6.5% to 8.8% a year in the equity funds, but 11.8% to 20.6% over 10 years. The window changes the story.

**Walk me through the Monte Carlo.** Rs 10,000 a month for 10 years. Each month I draw a random 21-trading-day block of the portfolio's real daily returns (block bootstrap keeps short-term clustering), 10,000 paths, seed 42. The 100% equity median is Rs 24.4L (5th to 95th percentile Rs 15.1L to Rs 40.5L) against Rs 12L invested; 60/40 gives Rs 21.3L with a much tighter range. The window includes a strong mid/small-cap run, so the central values are optimistic.

**Why did the optimiser put 40% in the money market fund?** That is the cap binding, not a discovery. I capped any single fund at 40%, and there is only one debt fund, so it cannot hold more. The result is in-sample on 5 years.

**Why is beta ~0 in your simulated scorecard?** Because the simulated NAVs aren't linked to the simulated benchmark (correlation -0.002). On real equity funds I would expect a beta near 1 and correlation 0.85 to 0.98 against a Nifty 50 proxy.

**What is VaR and CVaR?** VaR 95% is the daily loss exceeded on the worst 5% of days; CVaR is the average loss on those days. Real equity funds here have VaR of -1.4% to -1.6% and CVaR of -2.3% to -2.5%. I used the historical method because real returns have fat tails.

**Why did the old at-risk flag hit 97.8% of investors?** A fixed 35-day rule assumes monthly SIP mandates. Testing that assumption showed only 9% of gaps are 25-35 days and the median gap is 60 days, so the table isn't monthly-regular. My v2 uses each investor's own cadence and flags 26.7% of the 3,347 assessable investors, and I still label it a method demo.

**What was your biggest lesson?** Check data before trusting it. Five of six AMFI codes I first used belonged to other funds, and my own EDA insight about 0.90 correlation wasn't supported by my data. I fixed both and automated the checks.

**How would this scale?** SQLite is fine at 46K rows. For more funds or daily refresh: Postgres, incremental loads instead of rebuilding the DB, parameterised queries in the app.

---

## 8. Verified numbers (safe to quote)

- Warehouse: 40 funds, 46,000 NAV rows, 32,778 transactions (5,000 investors), 2 dimension + 8 fact tables, 10 SQL queries
- Validation: 11 checks, 2 pass (industry tables), 9 fail (simulated series)
- SIP inflows vs AMFI: 0 Cr gap on 9 months (Dec 2025: Rs 31,002 Cr); top-5 AMC AUM within 1.2%
- Real funds: equity 3Y CAGR 11.7% to 17.7%; max drawdowns -33% to -40%; equity correlation 0.73 to 0.89; worst rolling 3Y CAGR -5.9% (Nippon Large Cap)
- Frontier (5Y, 40% cap): Max Sharpe 12.5% return, 8.4% volatility, Sharpe 0.71
- Monte Carlo (Rs 12L invested): median Rs 24.4L (equity) and Rs 21.3L (60/40)

---

## 9. Resume bullets

**Mutual Fund Analytics Platform** | Python, SQL, Power BI, Streamlit

- Built a Python ETL pipeline (pandas, SQLAlchemy) that cleaned 10 datasets and loaded a star-schema SQLite database (2 dimension, 8 fact tables); wrote 10 SQL queries using window functions, CTEs and joins.
- Implemented CAGR, Sharpe, Sortino, drawdown, VaR/CVaR and a weighted fund-scoring model, reconciled against a reference scorecard.
- Wrote an automated validation suite (11 checks) comparing the data to AMFI figures and real mfapi.in NAVs; confirmed industry tables match AMFI, found the fund-level series were simulated and 5 of 6 AMFI codes mislabelled.
- Built a real-NAV analytics module: scorecard, SIP XIRR, rolling returns, Markowitz efficient frontier and a 10,000-path Monte Carlo SIP projection; detected and back-adjusted a 100x NAV unit break.
- Delivered a Power BI dashboard and a 6-page Streamlit app, including a Data Trust page comparing real and simulated return behaviour.

Add "(warehouse data simulated; analytics validated on real NAVs)" to the title line.

---

## 10. Remaining gaps (be honest if asked)

1. **Run `python scripts/fetch_real_funds.py`** once, with internet, to add a real Nifty 50 benchmark and more funds. This turns on real beta and alpha. It was only tested offline against a mock, so check its console output.
2. **Power BI file** still sits on the simulated tables.
3. **Notebooks 03 to 05** keep their original outputs; the corrected logic lives in the scripts and the report.
4. **Re-run the scripts locally** (see README) so the charts and CSVs on your machine are regenerated by your own run.
