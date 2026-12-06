# Task check [P4-T1]

- Task: [P4-T1] the pure sync reducer (`sync-state.ts`) and the command and status guards (`sync-command.ts`).
- Timestamp: 2026-12-05T22-40
- Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/shared/retailer-sync`
- EXIT_CODE: 0
- Output Summary: 2 suites, 37 tests passed, 0 failed. Prettier, ESLint, and `tsc --noEmit` exit 0 for the task's files.
- Branch: feature/target-walmart-sync-receipts-69-r2

## Files

- Added: `desktop/shared/retailer-sync/sync-state.ts` (state, event, and effect unions, `initialSyncState`, `isPausedState`, `reduceSync`).
- Added: `desktop/shared/retailer-sync/sync-command.ts` (`RETAILERS`, `SYNC_ACTIONS`, `RetailerSyncCommand`, `isRetailerSyncCommand`, `RetailerSyncStatus`, `isRetailerSyncStatus`, `isSyncRetailer`, `isSyncAction`).
- Added tests: `tests/desktop/shared/retailer-sync/sync-state.test.ts`, `tests/desktop/shared/retailer-sync/sync-command.test.ts`.

## Design notes

- `load_url` effects carry `target: "start" | "next"`; the controller resolves the URL, so the reducer and the status object hold no URL.
- `page_classified` carries an optional `fillOffered` flag (absent means false); `login_required` copies it, and `fillAttempted` is `windowVisible and fillOffered`.
- `submit_failed` carries the reason (`unknown_shape` or `sidecar_unavailable`); the -32004 mapping is done by the submit queue ([P4-T6]).
- A listed transition whose result equals the current state (for example `capturing` plus `order_history`) returns the same object and no `publish_status`, so the rule "every state change emits `publish_status`" holds in both directions.
- `idle(cancelled)` carries `lastSyncedAt` and `ordersImported` as null; the last success is read from `orders.sync.status`.
- The status guard accepts `lastSyncedAt` only in the `toISOString` form of the injected clock.

## Static checks (task files)

| Step | Command | Exit | Findings |
|---|---|---|---|
| Format | `npx prettier --check desktop/shared/retailer-sync tests/desktop/shared/retailer-sync` | 0 | `All matched files use Prettier code style!` |
| Lint | `npx eslint desktop/shared/retailer-sync tests/desktop/shared/retailer-sync` | 0 | 0 (an `security/detect-unsafe-regex` warning and a `prefer-optional-chain` error in the first run were fixed) |
| Type check | `npx tsc --noEmit` | 0 | 0 |

## Test selection

Rule (`### Test Selections`): the mirrored test files of the new production files and each test file the task creates; no other test imports the new modules.

| Suite | Command | Exit | Result |
|---|---|---|---|
| jest | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/shared/retailer-sync` | 0 | 2 suites, 37 tests passed (first run: 1 failure in the test's own reference-equality check of `publish_status`; fixed in the test) |

Named tests present: `listed transition yields the table state and effects` (it.each, 24 rows), `unlisted pair returns the unchanged state and no effect`, `every state change emits publish_status`, `user origin shows the window on login, challenge, and unknown`, `startup origin pauses without show_window`, `show_window_requested sets windowVisible and offers the fill once`, `only order_history resumes a paused state`, `settle with zero captures is no_expected_payload and with captures submits`, `submit_busy waits and submit_failed maps the reason`, `sync_requested restarts from error and cancel yields idle cancelled with hide_window`, `window_closed in a paused state is idle cancelled`, `command guard accepts the literal sets only`, `status guard rejects an extra key, a body, a URL, and free text` (plus `status guard accepts the exact field set of each state`).

Result: PASS
