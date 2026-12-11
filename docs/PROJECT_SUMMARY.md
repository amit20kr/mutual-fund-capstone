# Mutual Fund Analytics Capstone

This capstone combines a reproducible direct-growth NAV study with an AMFI industry review. The frozen 11 December 2026 snapshot includes 21 verified schemes and 68,979 validated NAV observations. The SQLite warehouse keeps simulated and real scheme identities and series distinct.

| Study | SQL |
| --- | --- |
| Active versus the Nifty 50 index-fund proxy | 01–02 for matched 3Y windows, 10 for the isolated sandbox contrast |
| SIP entry timing | 03–04 for rolling XIRR observations and coverage |
| Industry growth, calendar pattern and concentration | 05–09 for monthly and annual SIP, month-of-year shares, and AMC average AUM |

Start with [the three findings](../reports/Final_Report.md) and [the offline setup](../README.md). The original investor analysis and simulations sit in the method sandbox. Markowitz and Monte Carlo are research appendix examples.
