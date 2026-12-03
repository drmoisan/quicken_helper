# Task Check [P1-T1] (Remediation Cycle 1)

Timestamp: 2026-12-03T10-09
Command: sh SCRATCH/issue-46-static.sh tests/desktop/contracts/renderer-build-base.contract.test.ts; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/contracts/renderer-build-base.contract.test.ts
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Static steps clean; the Jest selection fails only on the planned `[expect-fail]` test.
- Changed files: `tests/desktop/contracts/renderer-build-base.contract.test.ts` (new).
- Selection: `tests/desktop/contracts/renderer-build-base.contract.test.ts`. Rule: each test file the task creates, plus every test that reads a changed configuration path (none; `### Test Selections` of the remediation plan).
- `npx prettier --check <file>`: exit 1 on the first pass (line wrap of the `outDir` assertion); `npx prettier --write` applied, the assertions were then restructured to `toMatch`, and the re-run printed `All matched files use Prettier code style!` with exit 0.
- `npx eslint <file>`: exit 0, 0 findings.
- `npx tsc --noEmit`: exit 0, 0 errors.
- Launcher `jest` over the selection: exit 1; 1 failed (`renderer Vite configuration sets a relative base`, expected), 1 passed (`renderer Vite configuration writes to dist/renderer`). The first launcher attempt at 2026-12-03T10-07 exited 75 (queue timeout) and was re-run; it is not a failure.
- Fail-before record: `.dev/active/0046-desktop-electron-shell/evidence/regression-testing/renderer-base-fail-before.2026-12-03T10-09.md`.
