# Task Check P1-T4 (Issue #49)

Timestamp: 2026-12-03T10-55
Command: sh SCRATCH/issue-49-taskcheck.sh desktop/renderer/merge/useSidecarTask.ts tests/desktop/renderer/merge/useSidecarTask.test.tsx; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/merge/useSidecarTask.test.tsx
EXIT_CODE: 0
Output Summary: format 0, lint 0, type check 0 (after one type fix in the test helper); 1 suite, 11 tests passed: subscribes before invoke; replays progress and finished received before the task_id response; ignores notifications for other task ids; reports determinate and indeterminate progress; resolves succeeded, failed, and cancelled outcomes; resolves failed when invoke rejects (covers an `ok: false` outcome and a rejected promise, per the deviation note); cancel sends task.cancel with the active task id; cancel without a task sends nothing; cancel ignores task_not_found; unsubscribes on finish and on unmount; keeps one subscription when onNotification returns nothing.

- Changed files: desktop/renderer/merge/useSidecarTask.ts and its mirrored test (new).
- Selection rule: mirrored test of the changed production file; no other test imports it yet.
- Debug-only coverage view (not gate evidence): useSidecarTask.ts 100% line and branch.
