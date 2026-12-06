# Task check [P4-T3]

- Task: [P4-T3] type-only retailer ports, the capture filter and buffer, the debugger capture adapter, and the fake retailer window.
- Timestamp: 2026-12-05T22-47
- Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/main`
- EXIT_CODE: 0
- Output Summary: 22 suites, 170 tests passed, 0 failed (the retailer subset: 4 suites, 26 tests). Prettier check, ESLint, and `tsc --noEmit` exit 0.
- Branch: feature/target-walmart-sync-receipts-69-r2

## Files

- Modified: `desktop/main/ports.ts` (type-only `DebuggerLike`, `RetailerWebContentsLike`, `RetailerWindowLike`, `RetailerSessionLike`).
- Added: `desktop/main/retailers/capture-filter.ts` (`ResponseInfo`, `CaptureEnvelope`, `MAX_CAPTURES` 200, `MAX_BODY_CHARACTERS` 4 MiB, `CaptureLimitExceededError`, `findRuleForUrl`, `matchCaptureRule`, `buildCapture`, `CaptureBuffer`).
- Added: `desktop/main/retailers/debugger-capture.ts` (`CaptureSink`, `DebuggerCapture`, `createDebuggerCapture`: attach and `Network.enable` at `start`, `Network.getResponseBody` only after `Network.loadingFinished` of an accepted response, document and capture-rule statuses, detach report, optional logger that receives a rule identifier only).
- Added: `tests/desktop/support/fake-retailer-window.ts` (`FakeDebugger`, `FakeRetailerWebContents`, `FakeRetailerWindow`).
- Added tests: `tests/desktop/main/retailers/capture-filter.test.ts`, `tests/desktop/main/retailers/debugger-capture.test.ts`.

## Static checks (task files)

| Step | Command | Exit | Findings |
|---|---|---|---|
| Format | `npx prettier --check desktop/main/ports.ts desktop/main/retailers tests/desktop/main/retailers tests/desktop/support/fake-retailer-window.ts` | 0 | `All matched files use Prettier code style!` |
| Lint | `npx eslint` (same paths) | 0 | 0 (two type-assertion errors in the fake of the first run were fixed without a suppression) |
| Type check | `npx tsc --noEmit` | 0 | 0 |

## Test selection

Rule (`### Test Selections`): mirrored tests of the new modules, the test files the task creates, and every test file that imports the changed `desktop/main/ports.ts` (type-only imports through the support fakes); selected as `tests/desktop/main`, a superset that holds every such file under `tests/desktop/main` and the new retailer tests.

| Suite | Command | Exit | Result |
|---|---|---|---|
| jest | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/main` | 0 | 22 suites, 170 tests passed |

Named tests present: `accepts only a response matching host, path, status, and MIME type`, `envelope holds kind, rule, and body only`, `buffer raises capture_limit_exceeded for an oversize body and for too many captures`; `requests a body only for an accepted response`, `never requests a body outside the allowlist`, `reports capture-rule statuses`, `reports detach` (plus `stop detaches without reporting, and a failed attach resolves false`, `skips a body the page discarded and decodes a base64 body`).

Result: PASS
