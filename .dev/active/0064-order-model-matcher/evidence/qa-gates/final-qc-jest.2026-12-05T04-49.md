# Final QC — Jest

Timestamp: 2026-12-05T04-49
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage; node SCRATCH/issue-64-jest-coverage.cjs . --files; node SCRATCH/issue-64-jest-coverage.cjs . --compare phase0 (run by SCRATCH/issue-64-finaljest-r1.sh)
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: none
Trigger files: none
Duration seconds: 492 (includes five launcher queue timeouts of 90 seconds each while other repositories held the machine test-suite lock)
Output Summary: Test Suites 61 passed, 61 total; Tests 624 passed, 0 failed. Totals line 100%, branch 100%. `--files` prints PASS for all seven TypeScript production files; `--compare phase0` prints no FAIL. `jest.config.cjs` is configuration outside `collectCoverageFrom` and is not measured.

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

Phase 0 baseline (`jest-coverage-baseline`): 57 suites, 590 passed, 0 failed. Final: 61 suites, 624 passed, 0 failed. No new failing test; no per-file or repository-wide drop.

Launcher exit 75 queue timeouts are recorded as queue timeouts, not failures.
