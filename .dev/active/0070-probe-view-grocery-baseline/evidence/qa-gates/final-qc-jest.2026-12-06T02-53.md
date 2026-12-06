# Final QC: Jest coverage gate on the merged head (P2-T3, remediation cycle 3)

Timestamp: 2026-12-06T02-53
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage
EXIT_CODE: 0
Head: 42fc23e21e5bbf79a275fd800a5b144d573bbc48 (code tree of the merged code head 8adba9c00d9fd63e0e71e2d85dd4d8fa3808bde6)
Pass type: full
Tier: CURRENT
Restart reason: none
Trigger files: none
Duration seconds: 5
Output Summary: one Jest coverage run through the launcher. Test suites: 121 passed, 0 failed, 121 total. Tests: 1265 passed, 0 failed, 1265 total. The passed count is above the cycle 2 final count of 1039.

- Coverage (all files, `artifacts/typescript/coverage/coverage-summary.json`): lines 100% (3456 of 3456), branches 100% (2054 of 2054), functions 100% (1002 of 1002), statements 100% (3506 of 3506).
- Every per-file threshold of `jest.config.cjs` is met (the run exits 0 and reports no threshold message); no file is below 100%.
- `Phase 0 baseline` (`evidence/baseline/jest-baseline.2026-12-05T13-53.md`): 739 passed; 100%. No new failing test and no drop.
- Log: `SCRATCH/issue-70-r3-final-jest.log`.

## Start-up busy re-run

Merged head: the code tree of 8adba9c00d9fd63e0e71e2d85dd4d8fa3808bde6. `tests/desktop/renderer/app.startup-busy.test.tsx` holds two tests and is part of the full run above; it was also run alone through the launcher (`sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/app.startup-busy.test.tsx --verbose`, exit 0, 2 passed, 2 total).

| Test | Result on the merged head |
|---|---|
| `no view shows a busy error after start-up` | passed |
| `the analysis start waits when another task is running` | passed |

- `desktop/renderer/orders/OrdersView.tsx` does not differ between `OLD_BASE` and `TIP` (`git diff --stat OLD_BASE TIP` lists no change for it), and it is absent from the branch diff from `BASE`.
- `desktop/renderer/app.tsx` does not differ between `OLD_BASE` and `TIP`, so the integration tip added no view to `App` and no start-up request of `App` itself. The retailer and receipt panels that the tip added render inside the Orders view through `desktop/renderer/orders/sources.ts`; the retailer panels read their status through `onRetailerSyncStatus` and the main-process sync controller, not through a sidecar request at mount, and the receipt panel invokes nothing at mount.
- No view that the integration tip added shows a busy error in the first test, so the stop rule does not apply.
