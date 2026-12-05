# Task check [P4-T6]

- Task: [P4-T6] the submit queue, the per-retailer sync controller, the start-up sync, and the retailer source scan.
- Timestamp: 2026-12-05T23-01
- Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/main tests/desktop/shared/retailer-sync`
- EXIT_CODE: 0
- Output Summary: 30 suites, 262 tests passed, 0 failed. Prettier check, ESLint (0 errors, 0 warnings), and `tsc --noEmit` exit 0. A diagnostic coverage run over `desktop/main/retailers/**`, `desktop/shared/retailer-sync/**`, and `desktop/main/json-rpc-client.ts` reported 100% statements, branches, functions, and lines for every file (its launcher exit was 1 only because the restricted `collectCoverageFrom` left the repository-wide threshold files without data; it is not the task check).
- Branch: feature/target-walmart-sync-receipts-69-r2

## Files

- Added: `desktop/main/retailers/submit-queue.ts` (`submitCaptures`, `SUBMIT_RETRY_INTERVAL_MS`, `SUBMIT_MAX_ATTEMPTS` 5, `SUBMIT_REQUEST_TIMEOUT_MS`, `SUBMIT_TASK_TIMEOUT_MS`; subscribes to notifications before the request so an early `task.finished` is kept; -32007 dispatches `submit_busy` and waits through `Timers`; -32004 maps to `unknown_shape`, every other failure and a task timeout to `sidecar_unavailable`; logs retailer, capture count, and outcome code only).
- Added: `desktop/main/retailers/sync-controller.ts` (`createSyncController`, `SETTLE_TIMEOUT_MS`; detail URLs come from `fillTemplate` over identifier-rule captures, deduplicated, rejected values dropped with a retailer-only warning; the settle timer runs only in `syncing` `navigating` or `capturing`; the debugger capture is stopped on entering `idle` or `error`; a capture received while paused is buffered and counted after the resume, and a limit reached while paused is reported after the resume; logs retailer and state names only).
- Added: `desktop/main/retailers/startup-sync.ts` (`createStartupSync`).
- Modified (micro-action, same phase): `desktop/main/retailers/capture-filter.ts` gains `CaptureBuffer.fits(capture)` so the controller checks the D12 limits without catching an error, and the MIME-type parameter strip uses `split(";", 1).join("")` instead of an unreachable `?? ""` fallback.
- Added tests: `tests/desktop/main/retailers/submit-queue.test.ts`, `sync-controller.test.ts`, `startup-sync.test.ts`, `retailer-source-scan.test.ts`.
- Added test support: `tests/desktop/support/fake-sync-sidecar.ts` (a `RequestSender` and notification source with queued replies and `task.finished` delivery). The plan does not name this file; it is recorded as a deviation.
- Modified tests (coverage of P4 branches): `debugger-capture.test.ts` (a body result without text; `start reuses a debugger that is already attached`), `login-fill.test.ts` (it.each case `result not an object`), `startup-sync.test.ts` (non-object status result).

## Static checks (task files)

| Step | Command | Exit | Findings |
|---|---|---|---|
| Format | `npx prettier --check` (task files) | 0 | `All matched files use Prettier code style!` |
| Lint | `npx eslint` (task files) | 0 | 0 (first run: four `no-unsafe-assignment` errors on spreads of `mock.calls` and one `detect-non-literal-fs-filename` warning; fixed by a typed `unknown[][]` flatten and literal `readFileSync` paths with a `readdirSync` completeness assertion) |
| Type check | `npx tsc --noEmit` | 0 | 0 |

## Test selection

Rule (`### Test Selections`): mirrored tests of `submit-queue.ts`, `sync-controller.ts`, `startup-sync.ts`, and `capture-filter.ts`; Grep of `tests/` for the stems (`sync-controller` is also imported by `startup-sync.test.ts`; `capture-filter` by `sync-controller.test.ts` and `debugger-capture.test.ts`); every test file created or edited. Run as `tests/desktop/main` and `tests/desktop/shared/retailer-sync`, a superset.

| Suite | Command | Exit | Result |
|---|---|---|---|
| jest | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/main tests/desktop/shared/retailer-sync` | 0 | 30 suites, 262 tests passed |

Named tests present: submit-queue: `busy reply waits and retries through Timers`, `attempt limit yields sidecar_unavailable`, `task failure -32004 yields unknown_shape and other failures sidecar_unavailable`. sync-controller: `start loads the start URL and publishes syncing`, `paused state issues no loadURL, input, or retry for any elapsed time`, `user login pause shows the window and order history hides it and resumes`, `startup sync with a valid session completes without showing the window`, `capture limit ends in error and sends no submit`, `rejected identifier appears in no load_url`, `published status passes isRetailerSyncStatus and holds no URL or body`, `two controllers are independent in state, window, and submissions`, `cancel and window close yield idle cancelled and submit nothing`, `successful submit publishes idle with time and imported count`, `logs hold no capture body`, `log records hold no URL or query string` (one shared fake logger; the real `createDebuggerCapture`, `submitCaptures`, and `createRetailerNavigationGuard`; runs ending in a submit, a navigation blocked for `blocked.invalid`, and a load failure; at least one record per run; no `://`, synthetic host, `page=2`, or `synthetic-query-value`). startup-sync: `dispatches for retailers with a recorded success only`, `dispatches at most once across sidecar restarts`, `dispatches nothing when the status call fails`, `no sync is requested when the scheduler advances while idle`. retailer-source-scan: `retailer modules import electron as types only`.

Result: PASS
