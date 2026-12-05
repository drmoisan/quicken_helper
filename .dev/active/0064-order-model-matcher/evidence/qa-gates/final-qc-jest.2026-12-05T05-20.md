# Final QC — Jest (restart pass)

Timestamp: 2026-12-05T05-20
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage; node SCRATCH/issue-64-jest-coverage.cjs . --files; node SCRATCH/issue-64-jest-coverage.cjs . --compare phase0 (run by SCRATCH/issue-64-finaljest-r1.sh)
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: [P6-T4] scope check found two new test files at or above 500 logical lines; both were split (`evidence/other/final-qa-restart.2026-12-05T05-18.md`)
Trigger files: tests/desktop/renderer/orders/OrdersView.test.tsx, tests/desktop/renderer/orders/OrdersView.pairing.test.tsx, tests/desktop/renderer/orders/ordersViewFixtures.ts, tests/sidecar/orders_harness.py, tests/sidecar/test_sidecar_handlers_orders.py, tests/sidecar/test_sidecar_handlers_orders_match.py
Duration seconds: 56
Output Summary: Test Suites 62 passed, 62 total; Tests 624 passed, 0 failed (the same 624 tests as the first pass, now in one more suite). Totals line 100%, branch 100%. `--files` prints PASS for all seven TypeScript production files; `--compare phase0` prints no FAIL. `jest.config.cjs` is configuration outside `collectCoverageFrom` and is not measured.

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
