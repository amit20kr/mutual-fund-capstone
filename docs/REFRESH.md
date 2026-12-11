# Reviewing an online refresh

The committed 11 December 2026 snapshot is the authoritative interview demo. Offline rebuilding does not fetch prices. A newer snapshot is a new analysis vintage and needs new figure contracts, report text and résumé review.

## Normal refresh

`python scripts/fetch_real_funds.py` validates every required scheme before replacing the raw NAV file. It checks the approved code, normalized scheme name, growth ISIN and direct-growth plan, at least 750 unique positive observations, and a latest NAV within ten calendar days of retrieval. Relative to the previous file, every scheme must keep its first date or extend earlier, keep its last date or extend later, and retain at least 99% of its row count. A missing scheme or a failed check leaves the previous file unchanged. A 1% allowance permits small interior date corrections, not truncation of the historical extent.

## Provider restatements, renames and mergers

1. Keep the committed file unchanged while reviewing the provider's change. Copy it to a candidate path, such as `data/raw/real_funds_nav_candidate.csv`, so coverage is compared with the old file even in a separate destination.
2. Reconcile any rename or merger to provider evidence and the growth ISIN. For a changed roster, copy and edit the universe CSV, retaining the code/name/ISIN/source record. Never use a name change to relabel an unrelated plan. A merger is a new history decision, not permission to splice two funds silently.
3. For an intentional loss of coverage or removal of a scheme, run the explicit override against the candidate. A reason is required. Identity, invalid-NAV and freshness failures still block publication.

```powershell
Copy-Item data/raw/real_funds_nav.csv data/raw/real_funds_nav_candidate.csv
python scripts/fetch_real_funds.py --destination data/raw/real_funds_nav_candidate.csv --allow-restatement --restatement-reason "Reviewed provider history revision, evidence recorded in the change review"
```

Use `--universe path/to/reviewed_universe.csv` only when the roster itself changed. The command reports all coverage exceptions and the reason. Save that output with the review. Check overlapping prices as well as counts, because a price restatement can preserve every date and row count. The override is not a general validation bypass.

4. Compare scheme identities, earliest/latest dates, counts, overlapping prices and benchmark eligibility. Never fill missing benchmark periods with another style. Rebuild on a candidate checkout and rerun the tests. The pinned résumé figures should fail on an unreviewed vintage change.
5. Update the dated provenance, expected figure contracts, findings, dashboard text and résumé together, then commit the new snapshot. Keep the prior commit accessible. The override alone does not approve a new demo vintage.
