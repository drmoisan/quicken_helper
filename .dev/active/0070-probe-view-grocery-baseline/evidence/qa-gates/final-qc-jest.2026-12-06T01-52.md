# Final QC: Jest coverage gate (P2-T3, remediation cycle 2)

Timestamp: 2026-12-06T01-51
Head: 1767361e4758b4af70a43ab3e8ae92c3ec20f037 (merged head; code tree of cfa66ea5143a2ffc487374c0f0ec989364c89d37)
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Restart reason: none
Trigger files: none
Duration seconds: 5
Output Summary: 100 suites passed; 1039 tests passed, 0 failed. Coverage from `artifacts/typescript/coverage/coverage-summary.json`: lines 100% (2629 of 2629), branches 100% (1576 of 1576), functions 100% (806 of 806), statements 100% (2668 of 2668). The run printed no threshold message, so every per-file threshold of `jest.config.cjs` is met.

## Comparison

| Figure | Phase 0 baseline | Cycle 1 final | This run | Result |
|---|---|---|---|---|
| Passed | 739 | 937 | 1039 | not below the cycle 1 final count |
| Failed | 0 | 0 | 0 | PASS |
| Lines | 100% | 100% | 100% | no drop |
| Branches | 100% | 100% | 100% | no drop |

## Start-up busy re-run

Tests of `tests/desktop/renderer/app.startup-busy.test.tsx` on the merged head:

| Test | Result in the full run | Result in the single-file re-run |
|---|---|---|
| `no view shows a busy error after start-up` | passed | passed |
| `the analysis start waits when another task is running` | passed | passed |

Single-file re-run command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/app.startup-busy.test.tsx --verbose`; exit code 0; 1 suite passed, 2 tests passed, 0 failed. The file holds exactly these two tests.

Differences between `OLD_BASE` (31e0ea0) and `TIP` (337f4eb):

- `desktop/renderer/orders/OrdersView.tsx` differs: one added display element in the order detail list (unit price and item tax). The change adds no request and no effect, so the start-up requests of the Orders view are unchanged.
- The start-up requests of `App` differ: the integration tip renders `ReviewView` inside the Merge provider, and `ReviewView` requests `review.rows.list` once the sidecar is ready. The Amazon import panel of the Orders view issues a request only on a user action.
- Result on the merged head: the first test asserts that no request of any view is answered with the busy code (`busyAnswers` is empty) and that the busy sentence is absent from the page; both hold with the review view present. No view the integration tip added shows a busy error, so the residual risk of Finding 4 of the first review did not occur.
