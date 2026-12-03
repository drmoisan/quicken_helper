# Coverage Comparison — Phase 0 vs Final (restart pass)

Timestamp: 2026-12-03T08-04
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-45-coverage-compare.py SCRATCH/issue-45-coverage-phase0.json artifacts/python/coverage.json
EXIT_CODE: 0
Output Summary: 83 files compared, 0 new files, 0 FAIL. Total line 95.36% -> 95.36%; total branch 92.85% -> 92.85%. No new failing test (1177 passed at baseline and final).

| Metric | Phase 0 | Final | Threshold (`CLAUDE.md`) | Result |
|---|---|---|---|---|
| Pytest passed / failed | 1177 / 0 | 1177 / 0 | no new failure | PASS |
| Line coverage | 95.36% | 95.36% | 85% | PASS |
| Branch coverage | 92.85% | 92.85% | 75% | PASS |
| Per-file drops | — | 0 of 83 | none | PASS |

TypeScript: no pre-change run exists; per-file results are in `final-qc-jest.2026-12-03T08-03.md` (4 files, 100% line and branch).
