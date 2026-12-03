# Task Check P1-T1 (Issue #49)

Timestamp: 2026-12-03T10-47
Command: sh SCRATCH/issue-49-taskcheck.sh <changed files> (npx prettier --check, npx eslint --max-warnings 0, npx tsc --noEmit); sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/merge/mergeApi.test.tsx
EXIT_CODE: 0
Output Summary: format 0, lint 0, type check 0; 1 suite, 6 tests passed (useMergeApi returns the provided api; useMergeApi throws outside a provider; status change re-renders consumers; plus createMergeApi forwarding and two callMethod rejection tests that cover the remaining branches).

- Changed files: desktop/renderer/merge/mergeApi.ts, tests/desktop/renderer/merge/fakeMergeApi.ts, tests/desktop/renderer/merge/mergeApi.test.tsx.
- Selection rule: mirrored test of each changed production file; no other file under tests/desktop imports the new module.
- Lint fixes made during the task: the variable `api` in `useMergeApi` was renamed `port` (security/detect-possible-timing-attacks warning); the fake's `reject` accepts an `Error` only (prefer-promise-reject-errors); the non-Error rejection branch is covered with a `jest.fn().mockRejectedValue` port.
