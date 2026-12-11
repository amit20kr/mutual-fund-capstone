# Approved modification record

This record follows the re-audit of `e7c5809` and Claude's supplied verdict. The target is a reproducible local analyst demonstration with defensible public claims. The [original audit](Full_Project_Audit.md) is preserved as a pre-remediation baseline, and [the e7c5809 re-audit](Reaudit_e7c5809.md) records the intermediate findings.

| Directive | Implemented choice and evidence |
| --- | --- |
| Style-matched Q1 or large-cap-only fallback | Used the explicitly permitted fallback. Queries 01–02 and Findings report only the four large-cap funds. The single UTI reference flag remains because no new style benchmarks were added. Mid, small and flexi cap are excluded from the benchmark conclusion. |
| Endpoint-year reporting and tracking ties | Query 01 groups 456 fund-windows by endpoint year. Query 02 exposes every start/end pair and outcome. The four peer index funds define a symmetric observed CAGR envelope. Missing coverage produces N/A, first becoming available in December 2024. The report explains dependence without asserting a statistical effective sample size. |
| Q2 matched endpoints and category split | Queries 03–04 pair scheme/month keys at both horizons. Each has 464 windows from 16 funds and 29 endpoint months. Each category has 116 windows per horizon. Shared NAV observation dates replace the trading-date claim. |
| Q3 additional quarters or a cross-sectional title | Used the explicitly permitted Q4 2025 cross-sectional scope. No concentration trend is claimed. Query 07 now reports same-quarter annual flow growth and the old month-share seasonality chart is removed. |
| History-preserving refresh and override | Earliest date cannot move later, latest date cannot move earlier, and per-scheme row loss cannot exceed 1%. Intentional restatements need `--allow-restatement` and a reason. Identity and NAV validation still apply. [Procedure](../REFRESH.md) covers reviewed renames, mergers and candidate snapshots. |
| Pin résumé figures | Tests pin 21 schemes, 68,979 NAV rows, 16 active funds, 1,824/464 stored SIP windows, 464 paired windows per horizon, 456 large-cap comparisons, 51 AUM houses and 55.85% rounded top-five share. The eight-row SIP correction log supports 40/48 before and 48/48 after. |
| Correct labels and obsolete materials | Sandbox CAGR is since sample start. Notebook 01 marks its provider-fetch cell optional/online. Data Trust separates nine legacy diagnostics from the primary reconciliation. Power BI is retired and the audit is under `docs/audit`. |
| Finalize résumé bullets after rerun | The [interview guide](../INTERVIEW_GUIDE.md) contains the revised, data-backed bullets and five-minute walkthrough. The external C1/E1 résumé documents require their file paths before they can be edited or certified. |
| Preserve and verify publication | [Publication record](Publication.md) records the old-main archive, reviewed branch and unauthenticated URL checks. |

## Verification

The offline pipeline, sandbox metrics, real scorecard and Data Trust report were regenerated. Twenty pytest cases cover data contracts, pinned figures, paired horizons, exact-date peer-band reconciliation, database integrity and refresh failure behavior. The shrink fixture rejects a 2,000-to-1,500-row replacement and preserves the old bytes by default, then permits the intentional replacement with an explicit reason. Independent cases exercise first-date, last-date, row-count and tolerance boundaries. An override cannot bypass a wrong-plan identity failure. A synthetic boundary fixture verifies ahead, behind, inclusive ties and the exclusion of N/A bands from the adjusted denominator.

An isolated rebuild began with raw/reference inputs and no database or scorecards. All four build scripts completed and all 20 tests passed there as well. All ten SQL outputs, both scorecards and the generated processed CSVs matched the candidate at an absolute and relative numeric tolerance of 1e-12. AppTest passed all five pages without application exceptions or warning elements, including the rendered analysis labels and sandbox column name. Current relative Markdown links resolved locally. This is a local application check, not a hosted reliability claim.

## Walkthrough for Claude's verdict

1. Compare the current [README](../../README.md), [findings](../../reports/Final_Report.md) and [résumé bullets](../INTERVIEW_GUIDE.md) with queries 01–09. The all-style headline, unmatched SIP boxes and concentration-change title are gone.
2. Run `python -m pytest -q`. Inspect the pinned-figure, paired-endpoint, tracker-band and shrink-regression tests. The correction log shows the eight original SIP discrepancies directly.
3. Open Findings, Industry and Data Trust. Explain why the four-peer band has N/A values in earlier years, why overlapping windows are not independent, and why one AUM quarter cannot show a trend.
4. Open the reviewed public branch and archive links in the publication record. Verify the current commit, rendered README and relative links without authentication.
5. Treat C1/E1 as a separate closure item until the actual documents carry the revised bullets and no retired Power BI or synthetic-data claims. Publication of the repository does not certify unseen résumés.
