# Task check P3-T1

Timestamp: 2026-12-05T14-30
Task: [P3-T1] add the `orders.amazon.import` literal to `TaskMethod`.

Changed files:
- desktop/renderer/merge/useSidecarTask.ts

Selection rule: the mirrored test file of the changed production file (`tests/desktop/renderer/merge/useSidecarTask.test.tsx`). The other importers of `useSidecarTask.ts` do not enumerate `TaskMethod`; the type change is covered by the repository type check.

Selection:
- tests/desktop/renderer/merge/useSidecarTask.test.tsx

## Steps

Command: npx prettier --check desktop/renderer/merge/useSidecarTask.ts
EXIT_CODE: 0
Output Summary: All matched files use Prettier code style.

Command: npx eslint desktop/renderer/merge/useSidecarTask.ts
EXIT_CODE: 0
Output Summary: 0 findings.

Command: npm run typecheck
EXIT_CODE: 0
Output Summary: tsc --noEmit reported 0 errors.

Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/merge/useSidecarTask.test.tsx
EXIT_CODE: 0
Output Summary: 1 suite passed; 15 passed, 0 failed. A first attempt exited 75 (queue timeout: lock held by another repository's pester suite) and was re-run; recorded as a queue timeout, not a failure.
