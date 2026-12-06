# Phase 0 baseline — Jest gate (P0-T5)

Timestamp: 2026-12-05T13-46
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Duration seconds: 8 (Jest reported time 7.541 s)
Tree: integration tip of `epic/all-in-one-helper-integration` (HEAD of `feature/split-builder-review-screen-68` before any Phase 1 change)
Output Summary:
- Test Suites: 75 passed, 75 total. Tests: 739 passed, 0 failed, 739 total.
- Repo-wide (from `artifacts/typescript/coverage/coverage-summary.json` `total`): lines 100% (1897/1897), branches 100% (1067/1067), statements 100% (1928/1928), functions 100% (590/590).
- `desktop/renderer/merge/useSidecarTask.ts`: lines 100% (88/88), branches 100% (30/30).
- `desktop/renderer/app.tsx`: lines 100% (28/28), branches 100% (18/18).
- `desktop/shared/protocol/v1-methods.ts`: lines 100% (7/7), branches 100% (0/0; the file has no branch, reported as 100%).
- Per-file figures read from `coverage-summary.json` with a helper script under `SCRATCH`. Every new TypeScript production file must reach the thresholds of `jest.config.cjs`; repo-wide coverage is 100/100, so the final comparison requires 100% on new files to keep the repo-wide figure from dropping.
