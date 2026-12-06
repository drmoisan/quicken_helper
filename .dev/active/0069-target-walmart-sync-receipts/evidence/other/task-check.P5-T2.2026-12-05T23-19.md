# Task check [P5-T2]

- Task: [P5-T2] the `CHANNEL_RETAILER_SYNC` handler and the entry wiring of the retailer windows, sessions, controllers, status delivery, and start-up sync.
- Timestamp: 2026-12-05T23-19
- Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/main tests/desktop/preload tests/desktop/shared/ipc tests/desktop/contracts`; `npm run lint:arch`
- EXIT_CODE: 0
- Output Summary: 35 suites, 283 tests passed, 0 failed; `npm run lint:arch` exit 0 (`no dependency violations found (82 modules, 257 dependencies cruised)`). Prettier check, ESLint (0 findings), and `tsc --noEmit` exit 0. A diagnostic coverage run over `index.ts`, `ipc-handlers.ts`, `notification-forwarder.ts`, `create-bridge.ts`, and `channels.ts` reported 100% statements, branches, functions, and lines for each (Phase 0 baseline of each: 100% line and branch).
- Branch: feature/target-walmart-sync-receipts-69-r2

## Files

- Modified: `desktop/main/ipc-handlers.ts` (`RetailerSyncControl` port; `IpcHandlerDeps.retailerControllers` (one per retailer); `CHANNEL_RETAILER_SYNC` handler: `isTrustedSender` first, then `isRetailerSyncCommand` (else -32602), then `start` dispatches `sync_requested` with origin `user`, `cancel` dispatches `cancel_requested`, `show_window` dispatches `show_window_requested`, `get_status` dispatches nothing, each on the named retailer's controller only; resolves to the controller status).
- Modified: `desktop/main/index.ts` (`createRetailerSync` per profile: `session.fromPartition(profile.partition)`, `denyPermissionRequest` and `denyPermissionCheck`, a hidden `BrowserWindow` from `buildRetailerWindowOptions`, `denyWindowOpen`, the navigation guard on `will-navigate` and `will-redirect` dispatching `navigation_blocked`, `did-stop-loading` to `pageStoppedLoading`, a `close` handler that hides the window and dispatches `window_closed` outside the quit sequence; one `createSyncController` per retailer (the debugger capture is created inside it) whose status goes to the main window on `CHANNEL_RETAILER_SYNC_STATUS`; `createStartupSync` fed with every sidecar status; `isFillOffered` returns true because `runLoginFill` reads `orders.sync.login_secret` and inserts nothing when no login is stored).
- Deviation (file the plan does not name): `desktop/main/notification-forwarder.ts` gains `forwardRetailerSyncStatus`, which sends on `CHANNEL_RETAILER_SYNC_STATUS` and stops once the main window is destroyed, so the entry adds no destroyed-window branch of its own. Test `forwards a retailer sync status on CHANNEL_RETAILER_SYNC_STATUS` added to `tests/desktop/main/notification-forwarder.test.ts`.
- Modified test support: `tests/desktop/support/ipc-handlers-harness.ts` (`FakeRetailerController` applying the real `reduceSync` and recording events, `createFakeRetailerControllers`, `IpcHarness.controllers`).
- Modified tests: `tests/desktop/main/ipc-handlers.test.ts` `registers exactly the four renderer-to-main channels` renamed `registers exactly the five renderer-to-main channels` (list gains `CHANNEL_RETAILER_SYNC`); `handlers resolve and never reject` (direct call gains throwing fake controllers; two retailer-sync invocations added to the list); `records a non-Error throw as text` (direct call gains fake controllers; assertions unchanged). `tests/desktop/main/index.test.ts`: the `electron` mock gains `session.fromPartition` and records retailer windows (no preload) separately from the main window, so `creates the window with buildWindowOptions` is unchanged; `registers IPC handlers and starts the lifecycle` (channel list gains `CHANNEL_RETAILER_SYNC`); new tests `requests each retailer partition by its profile name`, `creates retailer windows hidden with buildRetailerWindowOptions and no preload`, `installs the deny permission handlers and the window-open denial on each retailer` (the handlers are compared by name and by their answers because the entry loads in an isolated module registry), and for coverage of the wiring: `blocks a retailer navigation outside the allowlist on navigate and redirect`, `reports a stopped page load of a retailer window to its controller`, `sends a retailer status to the main window when a sync starts`, `closing a retailer window hides it and cancels, except during the quit sequence`, `starts a startup sync for a retailer with a recorded success once the sidecar is ready`.
- Added test: `tests/desktop/main/ipc-handlers.retailer-sync.test.ts`: `checks the sender before the payload and calls no controller for an untrusted sender` (includes a retailer `webContents`, also one reporting the index frame URL), `resolves -32602 and calls no controller` (it.each: unknown action, unknown retailer, non-object payload, missing payload), `start dispatches user origin to the named retailer only`, `cancel dispatches cancel_requested to the named retailer`, `show_window outside a paused state leaves the state unchanged`, `show_window in a hidden paused state reports the window visible`, `get_status returns the current status`.
- Unchanged as planned: the untrusted-sender tests of the four existing channels and `creates the window with buildWindowOptions`.

## Static checks (task files)

| Step | Command | Exit | Findings |
|---|---|---|---|
| Format | `npx prettier --check` (task files) | 0 | `All matched files use Prettier code style!` |
| Lint | `npx eslint` (task files) | 0 | 0 (first run: an unused import in `index.ts` and two `security/detect-object-injection` warnings, fixed by a computed destructuring lookup and a mapped comparison) |
| Type check | `npx tsc --noEmit` | 0 | 0 |
| Architecture | `npm run lint:arch` | 0 | 0 violations |

## Test selection

Rule (`### Test Selections`): mirrored tests of `ipc-handlers.ts`, `index.ts`, and `notification-forwarder.ts`; Grep of `tests/` for the stems `ipc-handlers`, `ipc-handlers-harness`, `notification-forwarder`, and `main/index` (all under `tests/desktop/main`); every test file created or edited; `tests/desktop/preload`, `tests/desktop/shared/ipc`, and `tests/desktop/contracts` for the channel constants. Run as the four folders above, a superset.

| Suite | Command | Exit | Result |
|---|---|---|---|
| jest | as above | 0 | 35 suites, 283 tests passed |

File sizes (logical lines): `desktop/main/index.ts` 221, `desktop/main/ipc-handlers.ts` 197, `tests/desktop/main/index.test.ts` 659 (above the 500-line guidance tier, below 700), `tests/desktop/main/ipc-handlers.test.ts` 378, `tests/desktop/main/ipc-handlers.retailer-sync.test.ts` 205.

Result: PASS
