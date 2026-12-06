# Task Check P2-T2 (remediation cycle 1)

Timestamp: 2026-12-06T01-04
Task: [P2-T2] finding 4, App-level test (test only)

## Changed files

- New: `tests/desktop/renderer/app.startup-busy.test.tsx` (`no view shows a busy error after start-up`, `the analysis start waits when another task is running`). No production file changed.

## Bridge model

`BusyRuleBridge` wraps `FakeQuickenHelperApi`. The busy rule is applied when a request arrives, in arrival order. Answers are delivered one at a time, in arrival order, with a render between them, because over the real bridge an answer does not reach the renderer in the step that sent the request. A first version that resolved each answer in the same step did not reproduce the reviewer's request order on the committed reducer, so it was replaced by this model.

## Selection and rule

Rule: the new test file. Selection: `tests/desktop/renderer/app.startup-busy.test.tsx`.

## Commands

Command: `npm run format:check`
EXIT_CODE: 0

Command: `npm run lint`
EXIT_CODE: 0

Command: `npm run typecheck`
EXIT_CODE: 0 (0 errors)

Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/app.startup-busy.test.tsx`
EXIT_CODE: 0
Output Summary: 1 suite passed; 2 tests passed, 0 failed.

## Fail-before check

The same command was run with `desktop/renderer/grocery/groceryState.ts` replaced by its content at `a526908` (the reducer before P2-T1); the working file was restored afterwards (helper `SCRATCH/issue-70-r1-revert-check.sh`).

EXIT_CODE: 1
Output Summary: 2 tests failed. `no view shows a busy error after start-up` failed on the request order: `grocery.analysis.run` was request 8 and `orders.match.list` request 9, so the match list request arrived while the analysis task was running. `the analysis start waits when another task is running` failed on the alert count (1 alert in the `Grocery Report` region).

## Acceptance

- Both tests pass on the tree after P2-T1, and the first fails when the reducer change of P2-T1 is reverted.
- `git diff --stat 87c1687 -- desktop/renderer/app.tsx desktop/renderer/orders/OrdersView.tsx` prints nothing: both files are unchanged against the reviewed code head. No `app.tsx` change was needed.
