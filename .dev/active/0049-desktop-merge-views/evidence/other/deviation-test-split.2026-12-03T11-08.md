# Deviation: Test Split and Line-Count Adjustments (Issue #49, [P2-T2])

Timestamp: 2026-12-03T11-08

## Test split (contingency of `## Execution Terms`)

With every [P2-T2] test in one file, `tests/desktop/renderer/merge/TransactionMatchView.test.tsx` exceeded 500 lines. Following the plan's contingency, the ten D4 path tests moved, under the same names, to `tests/desktop/renderer/merge/TransactionMatchView.errors.test.tsx`: `internal error`, `invalid params clears selection and re-requests the list`, `protocol mismatch disables actions`, `invalid state shows the load text`, `io error`, `input parse error resets load state`, `task not found outside cancel`, `task cancelled`, `busy warning keeps state`, and `unknown code`. The errors file also contains four supplementary failure-path tests that cover the error branch of each action: `internal error on the list refresh leaves state unchanged`, `why not matched reports a failed reason request`, `save reports a failed save task`, and `load reports a failed Excel load`.

## Further mechanical adjustments to keep each file below 500 lines

- The shared test helpers `renderView` and `matchedView` moved into `tests/desktop/renderer/merge/fakeMergeApi.ts`, which both view test files import.
- The details selector `selectionDetails(state, rows)` moved from `desktop/renderer/merge/TransactionMatchView.tsx` to `desktop/renderer/merge/transactionMatchReducer.ts`, beside `transactionEnablement`. It is a pure selector over the reducer state; the move adds no new file and no new module dependency (the reducer already imported `rowFormat.ts`). `transactionMatchReducer.test.ts` gains the test `selection details follow the focused table and ignore stale indices`.

Resulting line counts: TransactionMatchView.tsx 481, TransactionMatchView.test.tsx 498, TransactionMatchView.errors.test.tsx 321, fakeMergeApi.ts 468, transactionMatchReducer.ts 294.
