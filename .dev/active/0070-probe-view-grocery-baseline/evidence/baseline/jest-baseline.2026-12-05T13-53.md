# Phase 0 baseline: Jest gate (P0-T5)

Timestamp: 2026-12-05T13-53
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage
EXIT_CODE: 0
Output Summary:
- One full Jest coverage run through the launcher on the synced tree (integration tip; `BASE` equals `HEAD`). Tier: CURRENT. Duration: 5.76 seconds as reported by Jest.
- Test suites: 75 passed, 0 failed. Tests: 739 passed, 0 failed. Snapshots: 0.
- Repo-wide totals from `artifacts/typescript/coverage/coverage-summary.json` (the values P6-T5 compares): lines 100% (1897 of 1897); branches 100% (1067 of 1067); statements 100% (1928 of 1928); functions 100% (590 of 590).
- `desktop/shared/protocol/v1-methods.ts`: lines 100% (7 of 7); branches 100% (0 of 0, the file has no branch); statements 100%; functions 100% (1 of 1).
- `desktop/renderer/app.tsx`: lines 100% (28 of 28); branches 100% (18 of 18); statements 100%; functions 100% (9 of 9).
- Because every existing file is at 100%, any uncovered line or branch in a modified file is a drop against this baseline in P6-T5.
- Per-file figures were read from the summary with a helper script under SCRATCH (`issue-70-jest-coverage-read.cjs`).
