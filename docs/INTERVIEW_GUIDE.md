# Interview guide

## Opening

I built an offline Python, SQLite and Streamlit study using 21 provider-matched direct-growth schemes and AMFI industry tables. I compared four large-cap funds with a Nifty 50 index-fund proxy by endpoint year, modeled monthly SIP outcomes on matched endpoints, and corrected eight of 48 industry contribution values against a dated primary source. The demo runs from the committed snapshot.

## Five-minute walkthrough

1. Open **Findings**. Q1 has four large-cap funds and 456 overlapping three-year fund-windows. Point out the 2020 and 2021 results beside later years. Explain the four-index-fund tie envelope and why it is N/A before December 2024.
2. In Q2, both horizons use the same 29 endpoint months and 16 funds, giving 464 observations per horizon. Read the category boxes separately. Explain the ₹10,000 monthly cash flows and shared NAV observation dates.
3. In Q3 and **Industry**, distinguish SIP flow growth from the Q4 2025 AUM cross-section. Explain the 51-house denominator, the domestic fund-of-funds exclusion and 55.85% top-five share.
4. Open **Data Trust**. Show the correction record, separate real identities and synthetic labels, and explain that legacy diagnostics are not failing tests of the real data.
5. Use **Real Funds** for individual NAV histories. Unavailable horizons are blank. Open **Sandbox** only to explain scoring or simulation methods, with the synthetic labels visible.

## Questions to prepare for

**Did active funds beat passive investing?** I can describe this selected large-cap sample by endpoint year. I cannot generalize to all active funds. Nifty 50 is a large-cap yardstick, not every scheme's mandated benchmark. Mid, small and flexi cap are excluded from the Q1 conclusion. Fund NAVs already reflect ongoing expenses, including the proxy's expenses. Taxes and exit loads are excluded.

**Are 456 windows independent evidence?** No. They are four funds times 114 overlapping monthly endpoints. The endpoint range spans about three three-year horizon lengths, and the funds share market exposure. That is a descriptive warning about dependence, not an estimated statistical effective sample size. Selection of currently available funds also creates survivorship and selection limitations.

**What does the tracking band prove?** It measures the largest absolute same-window CAGR difference between UTI and four other Nifty 50 index funds. Returns inside that symmetric band count as ties. It is an observed comparison rule, not statistical significance or a standard tracking-error estimator. Axis has no full three-year window before December 2024, so earlier band-adjusted outcomes are N/A. The 96 eligible recent fund-windows all finish ahead, but they do not justify extending that result backward.

**Did you isolate entry timing?** No. I matched each scheme and endpoint across horizons and split the charts by category. Each category still combines four funds and overlapping periods, and the horizons start in different years. Variation reflects fund, market period and holding horizon together. The 1,824 stored three-year windows include older endpoints that the paired chart excludes.

**Why “shared NAV observation dates”?** The provider has a shared observation on Sunday, 31 March 2024. I do not treat the intersection as an exchange-session calendar. Contributions move to the next observed date and XIRR uses actual days.

**How did you verify the industry data?** Forty of 48 months matched initially. I corrected eight and reconciled all 48 against the frozen AMFI reference at ₹0 crore tolerance. For AUM, I summed 51 numeric house values from one official quarter-average table, excluding domestic fund-of-funds. The top-five share and HHI describe Q4 2025 only. I make no concentration-trend or seasonality claim.

**Can you defend the refresh?** A complete candidate must pass identity, positive NAV, unique date, minimum-history and freshness checks. Each scheme must retain its first and last observed dates and at least 99% of its previous row count. A 2,000-to-1,500-row mock preserves the old file by default. Reviewed source restatements require an explicit override and reason. The committed demo snapshot remains authoritative. [Refresh procedure](REFRESH.md)

## Résumé bullets

- Built an offline Python, SQLite and Streamlit study of 21 provider-matched direct-growth schemes with 68,979 NAV observations, comparing four large-cap funds across 456 overlapping three-year windows by endpoint year.
- Modeled ₹10,000 monthly SIPs for 16 active funds, comparing three- and ten-year XIRRs on 29 identical endpoint months, with 464 fund-windows per horizon split by category and shared NAV observation dates.
- Reconciled AMFI SIP contributions with 40 of 48 months matching initially, 8 corrected and 48/48 after correction, and measured a 55.85% top-five AUM share from 51 fund houses in Q4 2025.

The figure contracts are in [the tests](../tests/test_data_contracts.py), and the [findings report](../reports/Final_Report.md) supplies methods and limitations. Do not present the 40 sandbox funds or synthetic transaction volume as real research coverage. Do not claim a Power BI visualization for this deliverable. Power BI should return to the résumé Skills line only after the requested corrected-data PBIX has been built and checked.
