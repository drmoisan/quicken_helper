# Task Check P2-T2 (Issue #49)

Timestamp: 2026-12-03T11-08
Command: sh SCRATCH/issue-49-taskcheck.sh desktop/renderer/merge/TransactionMatchView.tsx desktop/renderer/merge/transactionMatchReducer.ts tests/desktop/renderer/merge/TransactionMatchView.test.tsx tests/desktop/renderer/merge/TransactionMatchView.errors.test.tsx tests/desktop/renderer/merge/fakeMergeApi.ts tests/desktop/renderer/merge/transactionMatchReducer.test.ts; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/merge
EXIT_CODE: 0
Output Summary: format 0, lint 0, type check 0; 10 suites, 129 tests passed.

- Changed files:
  - new: desktop/renderer/merge/TransactionMatchView.tsx, tests/desktop/renderer/merge/TransactionMatchView.test.tsx, tests/desktop/renderer/merge/TransactionMatchView.errors.test.tsx
  - edited: desktop/renderer/merge/transactionMatchReducer.ts (`selectionDetails` selector added), tests/desktop/renderer/merge/transactionMatchReducer.test.ts, tests/desktop/renderer/merge/fakeMergeApi.ts (view helpers and scripted results)
- Selection rule: the mirrored tests of the changed production files, plus every test that imports the changed fakeMergeApi.ts. Together these make up the whole `tests/desktop/renderer/merge` directory.
- Every test the plan names for [P2-T2] passes. The ten D4 path tests are in the errors file, as recorded in `deviation-test-split.2026-12-03T11-08.md`.
  - The load test asserts the three exact status lines: `Loaded 12 QIF transactions and 15 Excel groups (27 split rows).`, `Parsed 13 transactions from 240 lines; skipped 14.`, and `bad date on line 9`.
  - The headers test asserts the three header sets in column order.
  - The busy test asserts exactly one `invoke` of `match.transactions.pair`.
- Reconciled names, per upstream-contracts.2026-12-03T10-38.md and deviation-upstream-reconciliation.2026-12-03T10-38.md:
  - the save target is `merged_qif`
  - the save result fields are `output_path` and `transactions_written`
  - the QIF statistics field is `stats`
  - "Why not matched?" sends `{ include_reasons: true }` and reads `nonmatch_reason` from the bank row with the stored index
- No reconciled field is `ABSENT`, so no fallback assertion applies.
- Debug-only coverage view (not gate evidence): TransactionMatchView.tsx and transactionMatchReducer.ts are both at 100% line and branch coverage.
