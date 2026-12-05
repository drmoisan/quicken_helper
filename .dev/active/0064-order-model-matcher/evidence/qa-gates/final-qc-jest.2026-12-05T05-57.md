# Final QC — Jest (confirmation pass after the second restart)

Timestamp: 2026-12-05T05-57
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage; node SCRATCH/issue-64-jest-coverage.cjs . --files; node SCRATCH/issue-64-jest-coverage.cjs . --compare phase0 (run by SCRATCH/issue-64-finaljest-r1.sh at 2026-12-05T05-53)
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: [P6-T5] self-review found six loops without an intent comment in three Python production files; comments added (`evidence/other/final-qa-restart.2026-12-05T05-52.md`)
Trigger files: quicken_helper/orders/invariants.py, quicken_helper/orders/repository.py, quicken_helper/orders/matching/assign.py
Duration seconds: 76
Output Summary: Test Suites 62 passed, 62 total; Tests 624 passed, 0 failed. Totals line 100%, branch 100%. `--files` prints PASS for all seven TypeScript production files; `--compare phase0` prints no FAIL. `jest.config.cjs` is configuration outside `collectCoverageFrom` and is not measured.

## Per-File Coverage

| File | Phase 0 line | Phase 0 branch | Final line | Final branch | Result |
|---|---|---|---|---|---|
| `desktop/renderer/orders/sources.ts` | N/A - no pre-change run | N/A - no pre-change run | 100 | 100 | PASS |
| `desktop/renderer/orders/ordersFormat.ts` | N/A - no pre-change run | N/A - no pre-change run | 100 | 100 | PASS |
| `desktop/renderer/orders/ordersReducer.ts` | N/A - no pre-change run | N/A - no pre-change run | 100 | 100 | PASS |
| `desktop/renderer/orders/OrdersView.tsx` | N/A - no pre-change run | N/A - no pre-change run | 100 | 100 | PASS |
| `desktop/shared/protocol/v1-methods.ts` | 100 | 100 | 100 | 100 | PASS |
| `desktop/renderer/app.tsx` | 100 | 100 | 100 | 100 | PASS |
| `desktop/renderer/merge/useSidecarTask.ts` | 100 | 100 | 100 | 100 | PASS |
| Repository total | 100 | 100 | 100 | 100 | no drop |

## Baseline Comparison

Phase 0 baseline (`jest-coverage-baseline`): 57 suites, 590 passed, 0 failed. Final: 62 suites, 624 passed, 0 failed. No new failing test; no per-file or repository-wide drop.
