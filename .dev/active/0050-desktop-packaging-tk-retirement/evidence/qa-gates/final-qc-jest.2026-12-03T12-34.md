# Final QC: Jest

Timestamp: 2026-12-03T12-34
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage; poetry run python SCRATCH/issue-50-coverage.py --save final-jest
EXIT_CODE: 0
Output Summary: 56 suites passed, 581 tests passed, 0 failed; every configured `coverageThreshold` entry met (no threshold message); "All files" 100% statements, branches, functions, and lines. Snapshot `final-jest` saved (47 files). Phase 0: 55 suites, 572 tests, 100%. The difference is the new `sidecar-command.test.ts` suite (8 tests) and the new index test "packaged mode spawns the resolved sidecar hidden" (1 test).

Pass type: full
Tier: CURRENT
Restart reason: none (first pass)
Trigger files: none
Duration seconds: 4

## Consumed Artifacts

`artifacts/typescript/coverage/coverage-summary.json` (written by this run), saved as `SCRATCH/issue-50-saved-final-jest.json`.
