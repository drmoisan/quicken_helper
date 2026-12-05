# Jest Coverage Baseline ([P0-T3], Phase 0 baseline)

Timestamp: 2026-12-04T23-22
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage; then node SCRATCH/issue-64-jest-coverage.cjs . --save phase0
EXIT_CODE: 0
Output Summary:
- Test Suites: 57 passed, 57 total; Tests: 590 passed, 0 failed.
- Totals (coverage-summary.json): line 100%, branch 100% (statements 100%, functions 100%).
- desktop/shared/protocol/v1-methods.ts: line 100%, branch 100%.
- desktop/renderer/app.tsx: line 100%, branch 100%.
- desktop/renderer/merge/useSidecarTask.ts: line 100%, branch 100%.
- jest.config.cjs is outside collectCoverageFrom and is not measured.
- Saved as label `phase0` in SCRATCH for the [P6-T2] comparison; because the totals are 100/100, every new TypeScript file must reach 100% line and branch to pass `--compare`.
