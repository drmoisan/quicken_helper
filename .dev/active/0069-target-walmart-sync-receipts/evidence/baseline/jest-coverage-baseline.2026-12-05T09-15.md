# Jest Coverage Baseline (Phase 0 baseline, [P0-T3])

Timestamp: 2026-12-05T09-15
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage (launcher runs node run-jest.cjs); then python SCRATCH/issue-69-coverage.py --save phase0-jest
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: none
Duration seconds: 7
Output Summary:
- Test Suites: 70 passed, 0 failed, 70 total. Tests: 720 passed, 0 failed, 720 total.
- Totals (artifacts/typescript/coverage/coverage-summary.json): line 100.00%, branch 100.00%.
- desktop/shared/protocol/v1-methods.ts: line 100.00%, branch 100.00%.
- desktop/shared/ipc/channels.ts: line 100.00%, branch 100.00%.
- desktop/preload/create-bridge.ts: line 100.00%, branch 100.00%.
- desktop/main/ipc-handlers.ts: line 100.00%, branch 100.00%.
- desktop/main/index.ts: line 100.00%, branch 100.00%.
- desktop/main/json-rpc-client.ts: line 100.00%, branch 100.00%.
- desktop/renderer/orders/sources.ts: line 100.00%, branch 100.00%.
- Saved label `phase0-jest`. Note: the repo-wide Jest total is 100/100, so any uncovered new line or branch lowers the total.
