# Task Check P1-T2 (Issue #49)

Timestamp: 2026-12-03T10-50
Command: sh SCRATCH/issue-49-taskcheck.sh desktop/renderer/merge/errorMessages.ts desktop/renderer/merge/rowFormat.ts tests/desktop/renderer/merge/errorMessages.test.ts tests/desktop/renderer/merge/rowFormat.test.ts tests/desktop/renderer/merge/fakeMergeApi.ts; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/merge/errorMessages.test.ts tests/desktop/renderer/merge/rowFormat.test.ts tests/desktop/renderer/merge/mergeApi.test.tsx
EXIT_CODE: 0
Output Summary: format 0, lint 0, type check 0; 3 suites, 43 tests passed.

- Changed files: desktop/renderer/merge/errorMessages.ts, desktop/renderer/merge/rowFormat.ts (new); tests/desktop/renderer/merge/errorMessages.test.ts, tests/desktop/renderer/merge/rowFormat.test.ts (new); tests/desktop/renderer/merge/fakeMergeApi.ts (row builders `bankRow`, `excelRow` added).
- Selection rule: mirrored tests of the two production files, plus mergeApi.test.tsx, which imports the changed fakeMergeApi.ts.
- describeError: severity and text match the spec D4 table for every code (it.each over the internal codes and the twelve case rows, including both -32002 scopes, -32005 on cancel and otherwise, and the unknown code). `builds table cell text for each row kind` asserts bank `[date, amount, payee]`, Excel `[txn_id, date, amount, split_count]`, and the seven-cell pair array (reconciled `txn_id` for `id`).
- rowFormat.ts also holds the status-line builders (load, auto-match, save, category summary) in reconciled field names; their tests are additional rows of rowFormat.test.ts.
- Debug-only coverage view of the selection (not gate evidence): errorMessages.ts and rowFormat.ts 100% line and branch.
