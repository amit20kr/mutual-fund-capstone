# Publication verification

The reviewed analyst demo was published on 11 December 2026. After signed-out verification of the branch, commit and README links, public main was promoted using an explicit lease against the preserved old-main SHA.

- [Public repository](https://github.com/amit20kr/mutual-fund-capstone)
- [Reviewed branch](https://github.com/amit20kr/mutual-fund-capstone/tree/analyst-demo-reviewed-2026-12-11)
- [Verified analysis commit f865cfe](https://github.com/amit20kr/mutual-fund-capstone/commit/f865cfe2f4abe266be08b09f42de0fb6e43634e2)
- [Archived previous main](https://github.com/amit20kr/mutual-fund-capstone/tree/archive/pre-analyst-audit-2026-12-11), still at `cd1cfcd4599758c81d5bcb42e9413b186bd3dfba`

The in-app browser showed GitHub's signed-out Sign in and Sign up controls while the reviewed README and commit rendered. All six README-relative links opened as public files: refresh procedure, correction log, findings, interview guide, warehouse dictionary and modification record. The default main was updated only after these checks. This record adds documentation to the verified analysis commit.

## Original and public commit identities

GitHub rejected the first push with GH007 because the local commits contained a private author email. All five unpublished local commits were recreated using the account's GitHub noreply address. For every pair below, Git tree IDs were identical. Only author/committer email metadata and the resulting parent/commit IDs changed. The original local history remains on `local/private-email-original-review-2026-12-11` and was not pushed. GitHub email privacy remains enabled. [GitHub commit-email documentation](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address)

| Original local commit | Equivalent public commit |
| --- | --- |
| `d12f6fa2ea3d6b075b4288417209cf806561649d` | [`37e9c967f2b333a1ac9222421f76a6aaa81f5cfc`](https://github.com/amit20kr/mutual-fund-capstone/commit/37e9c967f2b333a1ac9222421f76a6aaa81f5cfc) |
| `28015570d4545b43263801ccbe324f5952f1d6ec` | [`7d9302fa5ac3bd2270e8bda663dc86aaec67917a`](https://github.com/amit20kr/mutual-fund-capstone/commit/7d9302fa5ac3bd2270e8bda663dc86aaec67917a) |
| `0289db0fd908bbd692b975a50c98f8223f524309` | [`6ea5619159caa3d2df89ee1a9859d8dc7772029f`](https://github.com/amit20kr/mutual-fund-capstone/commit/6ea5619159caa3d2df89ee1a9859d8dc7772029f) |
| `e7c580970807a2a185926b8d00c0cd0c342e7d70` | [`963f94c2c6922e0070b979463f4737892c4239fa`](https://github.com/amit20kr/mutual-fund-capstone/commit/963f94c2c6922e0070b979463f4737892c4239fa) |
| `8bd7950c40e8e19f2585fde3b43242df62de88a4` | [`f865cfe2f4abe266be08b09f42de0fb6e43634e2`](https://github.com/amit20kr/mutual-fund-capstone/commit/f865cfe2f4abe266be08b09f42de0fb6e43634e2) |

Historical references to `e7c5809` and the SIP correction log's `d12f6fa` refer to the original local audit identities. Their public equivalents are listed above. Review the current public commit or the mapped equivalent when verifying the project, rather than expecting the private-email local SHA to resolve publicly.

The external C1/E1 résumé documents have not been certified because their paths were not supplied. Revised bullets and the interview walkthrough are published in [the interview guide](../INTERVIEW_GUIDE.md).
