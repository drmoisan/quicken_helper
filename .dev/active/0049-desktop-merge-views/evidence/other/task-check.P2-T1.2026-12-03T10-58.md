# Task Check P2-T1 (Issue #49)

Timestamp: 2026-12-03T10-58
Command: sh SCRATCH/issue-49-taskcheck.sh desktop/renderer/merge/IndexedRowTable.tsx desktop/renderer/merge/TaskStatusBar.tsx tests/desktop/renderer/merge/IndexedRowTable.test.tsx tests/desktop/renderer/merge/TaskStatusBar.test.tsx tests/desktop/renderer/merge/fakeMergeApi.ts; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest <selection>
EXIT_CODE: 0
Output Summary: format 0, lint 0 (after replacing an indexed read in the shared fake's `rowAt` helper with `Array.prototype.at`), type check 0; 8 suites, 91 tests passed. The eight named tests pass (renders value-equal rows as distinct rows; marks only the selected row aria-selected; click and keyboard select report the row index; renders the empty state; determinate progress; indeterminate progress; cancel calls onCancel while running; alert region shows severity and text, run for the four severities).

- Changed files: desktop/renderer/merge/IndexedRowTable.tsx, desktop/renderer/merge/TaskStatusBar.tsx and their mirrored tests (new); tests/desktop/renderer/merge/fakeMergeApi.ts (helper `rowAt` added).
- Selection rule: mirrored tests of both production files plus every test that imports the changed fakeMergeApi.ts (the six Phase 1 merge tests).
- Debug-only coverage view (not gate evidence): IndexedRowTable.tsx and TaskStatusBar.tsx 100% line and branch.
