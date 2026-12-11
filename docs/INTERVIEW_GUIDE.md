# Interview guide

## Opening

I built a local analytics workflow around 21 verified direct-growth schemes and AMFI industry tables. I compared active funds with a Nifty 50 index fund on matched dates, modeled the range of historical monthly SIP outcomes, and reconciled the complete 48-month industry SIP series to a dated primary source. The workbook-sized demo runs offline from the checked-in snapshot.

## Five-minute walkthrough

1. Open **Findings**. Explain the shared dates, fee treatment, and sample for each of the three charts.
2. Open **Real Funds** and choose two schemes. Point out that the growth comparison starts from the first displayed NAV and that unavailable horizons are blank.
3. Open **Industry**. Explain the same-month YoY comparison and the denominator for the top-five AUM share.
4. Open **Data Trust**. Explain how the provider code and growth ISIN stay separate from the original synthetic identity, and how the dated AMFI reference handles revisions.
5. Open **Sandbox** only when asked to demonstrate a scoring or risk technique. The research appendix is optional.

## Questions to prepare for

**Why is the Nifty 50 a partial comparison?** The proxy is a direct-growth index fund, so it includes its own fund expenses and tracking difference. It is closest to a large-cap comparison. The mid, small and flexi cap groups have different investment exposures. The overlapping windows and selection of currently available funds limit any inference beyond the sample.

**What did timing change?** From the post-refresh run, the latest completed November 2026 sample had 3Y XIRRs of 3.1%–13.0% and 10Y XIRRs of 12.5%–21.4% across 16 active funds. Both distributions cover different endpoint periods. Explain the broader historical range using the Findings chart.

**How did you verify the industry data?** All 48 contribution months matched the frozen AMFI reference at a ₹0 crore tolerance after corrections. The concentration result uses the full sourced cross-section of 51 numeric quarter-average fund-house AUM values, excluding domestic fund-of-funds. [Findings and sources](../reports/Final_Report.md)

## Résumé bullets

- Built an offline Python, SQLite and Streamlit study of 21 verified direct-growth schemes with 68,979 NAV observations, and compared 16 active funds with a Nifty 50 index-fund proxy across 1,824 matched rolling three-year fund-windows.
- Measured historical SIP entry-timing sensitivity from 1,824 three-year and 464 ten-year active fund-windows using rolling XIRR and shared trading dates.
- Reconciled 48 of 48 monthly SIP contribution values against a versioned AMFI source and measured AMC concentration from a 51-house quarterly average AUM cross-section.
