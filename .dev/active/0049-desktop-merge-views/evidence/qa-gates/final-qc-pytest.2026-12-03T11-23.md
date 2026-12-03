# Final QC: pytest (Issue #49)

Timestamp: 2026-12-03T11-23
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov-branch --cov-report=term-missing --junitxml=artifacts/python/issue49-junit.xml; env -u VIRTUAL_ENV poetry run python SCRATCH/issue-49-pytest-coverage.py . --totals; env -u VIRTUAL_ENV poetry run python SCRATCH/issue-49-pytest-coverage.py . --compare phase0
EXIT_CODE: 0
Output Summary: 1465 passed, 0 failed, in 10.03 s; the Phase 0 baseline was also 1465 passed. Totals are 96.04% line and 93.5% branch, the same as Phase 0. `--totals` printed PASS and exited 0; `--compare phase0` compared 93 entries, printed no FAIL line, and exited 0.

Pass type: full
Tier: CURRENT
Restart reason: suppression tokens removed from a test file after the [P3-T4] scan (evidence/other/final-qa-restart.2026-12-03T11-22.md)
Trigger files: tests/desktop/renderer/merge/mergeSourceScan.test.ts
Duration seconds: 13 (launcher wall clock)

| Measure | Final | Phase 0 |
|---|---|---|
| Passed tests (whole suite) | 1465 | 1465 |
| `tests/gui_viewers/` passed tests (JUnit `classname="tests.gui_viewers..."` count) | 172 | 172 |
| Line coverage total | 96.04% | 96.04% |
| Branch coverage total | 93.5% | 93.5% |

- S-12 and U-9: the Tk interface tests pass with the same count as Phase 0, and no Python file changed (see scope-check).
