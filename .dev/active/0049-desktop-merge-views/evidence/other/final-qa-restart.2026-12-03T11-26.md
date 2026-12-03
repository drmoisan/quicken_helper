# Final QA Restart 2 (Issue #49)

Timestamp: 2026-12-03T11-26
Command: sh SCRATCH/issue-49-taskcheck.sh desktop/renderer/merge/useSidecarTask.ts desktop/renderer/merge/TransactionMatchView.tsx desktop/renderer/merge/CategoryMatchView.tsx tests/desktop/renderer/merge/useSidecarTask.test.tsx; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/merge tests/desktop/renderer/app.test.tsx tests/desktop/renderer/app.status-banner.test.tsx
EXIT_CODE: 0
Output Summary: The [P3-T5] self-review found a Reusability FAIL under `.claude/rules/general-code-change.md` ("Avoid copy-paste; share behavior via composition or helper methods"). `TransactionMatchView.tsx` and `CategoryMatchView.tsx` each held identical copies of `runAction`, `handleError`, `callOrFail`, `runTask`, and `cancel`, about 60 lines per view.
- Fix: the helpers now live once in `createActionRunner(api, task, dispatch, refreshList)` in `desktop/renderer/merge/useSidecarTask.ts`, an existing plan file. The function is typed against the shared `RunnerAction` subset that both reducers accept. Each view keeps only its own `refreshList`.
- New unit tests in `tests/desktop/renderer/merge/useSidecarTask.test.tsx`:
  - `runAction dispatches taskStarted and taskEnded around the operation`
  - `callOrFail resolves the result, or dispatches the error and refreshes on invalid params`
  - `runTask resolves the task result, or null after dispatching the error`
  - `cancel dispatches only a cancel error, marked as cancelling`
- Task check: format 0, lint 0, type check 0; 16 suites and 164 tests passed.
- Debug-only coverage view: useSidecarTask.ts, TransactionMatchView.tsx, and CategoryMatchView.tsx are each at 100% line and branch coverage.

- Restart: the final QA loop re-runs from [P3-T1], and the [P3-T1] to [P3-T4] artifacts are rewritten with later timestamps.
- Trigger files:
  - desktop/renderer/merge/useSidecarTask.ts
  - desktop/renderer/merge/TransactionMatchView.tsx
  - desktop/renderer/merge/CategoryMatchView.tsx
  - tests/desktop/renderer/merge/useSidecarTask.test.tsx
- Line counts after the fix:
  - useSidecarTask.ts 267
  - TransactionMatchView.tsx 426
  - CategoryMatchView.tsx 272
  - useSidecarTask.test.tsx 454
