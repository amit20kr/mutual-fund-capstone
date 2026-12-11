# Mutual Fund Analytics Capstone

The frozen 11 December 2026 snapshot has 21 provider-matched direct-growth schemes and 68,979 NAV observations. The offline SQLite warehouse keeps real and simulated identities separate, and Streamlit presents three research questions.

| Study | SQL and scope |
| --- | --- |
| Large-cap returns versus a Nifty 50 index-fund proxy | 01–02 show 456 overlapping three-year fund-windows by endpoint year and a four-index-fund tracking tie envelope when covered |
| SIP outcomes on matched endpoints | 03–04 compare 464 windows per horizon across 16 active funds and 29 identical endpoint months, split by category |
| SIP growth and Q4 2025 concentration | 05–09 show monthly, annual and quarterly contributions and the 51-house AUM cross-section |
| Isolated method control | 10 shows unverified input-reported alpha for the synthetic sandbox |

Start with [the findings](../reports/Final_Report.md), [offline setup](../README.md) and [interview guide](INTERVIEW_GUIDE.md). The original investor analytics, Markowitz and Monte Carlo exercises remain optional methods. Power BI is retired. [Audit records](audit/Approved_Modifications.md) separate the original baseline from the reviewed revisions.
