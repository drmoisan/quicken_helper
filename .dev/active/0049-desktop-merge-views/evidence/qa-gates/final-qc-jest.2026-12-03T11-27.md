# Final QC: Jest (Issue #49)

Timestamp: 2026-12-03T11-27
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage; node SCRATCH/issue-49-jest-coverage.cjs . --totals; node SCRATCH/issue-49-jest-coverage.cjs . --files; node SCRATCH/issue-49-jest-coverage.cjs . --compare phase0
EXIT_CODE: 0
Output Summary: 47 suites and 363 tests passed, 0 failed; the Phase 0 baseline was 33 suites and 204 tests. Repository totals are 100% line and 100% branch (Phase 0: 100% and 100%). `--totals` exit 0; `--files` prints PASS for all twelve files, exit 0; `--compare phase0` compared 26 entries and printed no FAIL line, exit 0.

Pass type: full
Tier: CURRENT
Restart reason: self-review reusability fix, the shared action runner (evidence/other/final-qa-restart.2026-12-03T11-26.md); earlier restart: suppression removal (evidence/other/final-qa-restart.2026-12-03T11-22.md)
Trigger files: desktop/renderer/merge/useSidecarTask.ts, desktop/renderer/merge/TransactionMatchView.tsx, desktop/renderer/merge/CategoryMatchView.tsx, tests/desktop/renderer/merge/useSidecarTask.test.tsx
Duration seconds: 3 (launcher wall clock; Jest reported Time: 2.884 s)

- Coverage reporters: the configured `text`, `json-summary`, and `lcov`.
- Configured per-file thresholds: the eleven new entries and the existing shell entries were enforced, and the run exited 0.
- Per-file results: coverage-per-file.2026-12-03T11-27.md.
