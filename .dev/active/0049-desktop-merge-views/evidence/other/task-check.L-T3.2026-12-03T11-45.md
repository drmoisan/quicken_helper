# Task Check — [L-T3] root component tests against the combined root

Timestamp: 2026-12-03T11-45
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/app.test.tsx tests/desktop/renderer/app.convert.test.tsx tests/desktop/renderer/app.status-banner.test.tsx
EXIT_CODE: 0
Output Summary: Test Suites: 3 passed, 3 total; Tests: 8 passed, 8 total.

## Changed files

- `desktop/renderer/app.tsx` (MC-1 resolution, [L-T1])
- `jest.config.cjs` (MC-2 resolution, [L-T2])
- `tests/desktop/renderer/app.test.tsx` (test adjustment, this task)

## Selection

The three root component tests named in [L-T3]; they import `desktop/renderer/app.tsx`.

## First run

- Same command, EXIT_CODE: 1. Test Suites: 1 failed, 2 passed; Tests: 1 failed, 7 passed.
- Failure: `App › renders the Merge view with a fake client` expected `api.statusListeners.size` to be 1 and received 2.
- Cause: the combined root also renders `ConvertViewHost`, whose adapter (`createConvertApiAdapter`, issue #48) subscribes to `onStatus` directly. The status store shared by the banner and the Merge port (MD19) still holds one listener.

## Adjustment

- `tests/desktop/renderer/app.test.tsx`: the assertion now expects 2 listeners, with a comment naming the shared status store and the Convert adapter. No production file was changed for this task.
- `tests/desktop/renderer/app.convert.test.tsx` and `tests/desktop/renderer/app.status-banner.test.tsx` passed unchanged.
