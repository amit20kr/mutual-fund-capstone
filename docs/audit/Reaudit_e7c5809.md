# Re-audit of e7c5809

**Historical review scope.** Commit `e7c580970807a2a185926b8d00c0cd0c342e7d70`, reviewed on 11 December 2026 against the approved analyst-demo remediation. This document records the state before the later [approved modifications](Approved_Modifications.md). It is not the current release verdict.

The four original phases were present and the worktree was clean. The re-audit rebuilt the exact archived commit from its raw and reference data, ran ten pytest checks, reconciled all ten SQL results and both scorecards, and exercised all five Streamlit pages through AppTest. It also reconciled 68,979 NAV observations to the warehouse and checked SQLite integrity and foreign keys. These were local and isolated-copy checks, not a hosted deployment test.

| Finding at e7c5809 | Interview consequence |
| --- | --- |
| The local repository had no remote. Public main was `cd1cfcd4599758c81d5bcb42e9413b186bd3dfba`, and GitHub could not resolve e7c5809. | The public link did not demonstrate the audited project. |
| The headline pooled 16 active funds against a single Nifty 50 proxy. | The 76.3% headline mixed styles and did not demonstrate style-matched outperformance. The 69.5% large-cap figure was closer to the benchmark but still pooled overlapping periods. |
| SIP boxes used 1,824 three-year and 464 ten-year windows over different endpoint periods. | The chart mixed endpoint composition, funds and horizons, so it did not isolate entry timing. |
| The dashboard asked how concentration changed, but the sourced AUM covered only Q4 2025. | The 55.85% top-five share was supported as a cross-section only. Month-of-year SIP shares were also confounded by within-year growth. |
| Refresh checked scheme membership, minimum count and freshness, but not retained coverage. | Two valid schemes with 1,000 rows each could be replaced by 750 rows each, silently shrinking history. |
| Sandbox full-sample CAGR was called since inception, notebook 01 could fetch online, and legacy diagnostics appeared as FAIL checks. | Labels could be misunderstood as launch-date returns, offline execution guarantees or failures of the corrected real data. |

The reviewed data supported 21 provider-matched direct-growth schemes, 68,979 NAV observations, 16 active funds, 48/48 corrected SIP months and a 51-house Q4 2025 AUM cross-section. The original SIP input had 40 of 48 matches, with eight corrected amounts. No Power BI deliverable remained current.

The review recommended approval of the local offline demo with wording and analytical modifications, and a hold on the public link. Claude's subsequent verdict added concrete closure requirements, including endpoint-year reporting, a tracking tie band, matched SIP endpoints, refresh regression guards, pinned résumé figures and archived publication of the previous public main. See [the modification record](Approved_Modifications.md) for the implemented choices and remaining external résumé dependency.
