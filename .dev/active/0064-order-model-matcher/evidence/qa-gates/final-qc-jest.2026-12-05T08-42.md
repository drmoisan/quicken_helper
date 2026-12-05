# Final QC: Jest Full Gate with Coverage and Renderer Build (cycle 2)

Timestamp: 2026-12-05T08-42
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage; npm run build:renderer
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: none
Trigger files: none
Duration seconds: 5
Output Summary: head 69299aded91718a469797554f92b6be3213244ff. Jest 70 suites passed of 70, 720 tests passed of 720, 0 failed (against 590 passed in the `Phase 0 baseline`, `evidence/baseline/jest-coverage-baseline.2026-12-04T23-23.md`); no per-file coverage threshold failure (the `jest.config.cjs` per-file gate covers both `ordersProductionFiles` and `settingsProductionFiles`). Totals from `artifacts/typescript/coverage/coverage-summary.json`: 100% lines, 100% branches over 58 files. `desktop/shared/protocol/v1-methods.ts` 100% lines, 100% branches; `desktop/renderer/app.tsx` 100% lines, 100% branches. 0 files below 85% lines or 75% branches. `npm run build:renderer` exit 0.

## Notes

- Launcher run-scope record: scope `full`, started 08:39:58Z, completed 08:40:03Z (Jest reports 5.135 s); one attempt, no queue timeout.
- Integration and golden lanes are excluded by the launcher.
