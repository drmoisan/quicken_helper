# Jest Coverage Baseline (Phase 0 baseline)

Timestamp: 2026-12-03T13-50
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage; then poetry run python SCRATCH/issue-58-coverage.py --save phase0-jest --jest --totals
EXIT_CODE: 0
Output Summary:
- Test Suites: 56 passed, 56 total; Tests: 581 passed, 0 failed (one Jest run through the launcher, normal parallel workers; queue retries 0).
- Totals (All files): statements 100%, branches 100%, functions 100%, lines 100%; `--totals` prints PASS for both metrics.
- desktop/renderer/merge/rowFormat.ts: statements 100%, lines 100%, branches 100% (as expected).
- Snapshot `phase0-jest` saved with 47 production files.
