# Task check [P5-T3] - 2026-12-05T23-28 (UTC)

Task: renderer retailer panels (`retailer-sync/`, `target/`, `walmart/`), the `target` and `walmart` entries of `ORDER_SOURCES`, and the existing test updates named by the plan.

## Commands and results

| Step | Command | Exit | Findings |
|---|---|---|---|
| Format | `npx prettier --check desktop/renderer/orders tests/desktop/renderer tests/desktop/support` | 0 | 0 |
| Lint | `npx eslint --max-warnings 0 desktop/renderer/orders tests/desktop/renderer/orders tests/desktop/renderer/app.test.tsx tests/desktop/support/fake-quicken-helper-api.ts` | 0 | 0 |
| Type check | `npx tsc --noEmit` | 0 | 0 |
| Architecture (diagnostic) | `npm run lint:arch` | 0 | 0 violations (88 modules, 280 dependencies) |
| Tests | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer` | 0 | 47 suites, 569 tests passed |

The selection `tests/desktop/renderer` includes `orders/OrdersView.test.tsx`, `orders/OrdersView.pairing.test.tsx`, `orders/sources.test.ts`, `orders/sources.retailers.test.ts`, `orders/retailer-sync/*.test.ts(x)`, and `app.test.tsx`, plus the other `App` tests that mount the shipped panels (`app.status-banner`, `app.convert`, `app.settings`).

## Diagnostic coverage (no gate)

`run-test-suite.sh jest tests/desktop/renderer --coverage --collectCoverageFrom=<P5-T3 production files>`: 100% statements, branches, functions, and lines for `retailerSyncView.ts`, `useRetailerSync.ts`, `RetailerSyncPanel.tsx`, `StoredLoginForm.tsx`, `TargetSyncPanel.tsx`, `WalmartSyncPanel.tsx`, and `sources.ts`.

## Plan-named tests present

- `retailerSyncView.test.ts`: `maps each state to its label and actions` (it.each), `selects the error sentence by reason code`, `maps not-imported entries to rows`.
- `RetailerSyncPanel.test.tsx`: `renders the label and detail of each state` (it.each), `Sync now sends start for its retailer only and shows syncing when the status arrives`, `Show window sends show_window and keeps the status`, `Cancel sends cancel`, `shows the last sync time and imported count`, `lists each not-imported order with its reason and stated amounts`, `re-reads the sync status when the state becomes idle`, `shows the status-unavailable sentence on -32007`, `unknown_shape error shows its sentence and offers Sync now`.
- `StoredLoginForm.test.tsx`: `option is off with nothing stored`, `storing sends set_login for its retailer and clears the password input`, `clearing sends clear_login and shows the option off`, `no rendered text holds the stored password`.
- `sources.retailers.test.ts`: `registry holds the Target and Walmart entries from their own component files`.

## Existing tests updated per the plan

- `ordersViewFixtures.ts`: `renderOrders` defaults `sources` to `[]`.
- `OrdersView.test.tsx`: renamed `renders the empty-registry text for an empty list`, passes `[]`.
- `sources.test.ts`: renamed `ORDER_SOURCES is a validated registry`.
- `app.test.tsx`: `renders the Orders view inside the Merge provider` asserts the `target` and `walmart` regions inside `Sources`; `statusListeners.size` stays 2.
- `fake-quicken-helper-api.ts`: `defaultResult` returns `{retailers: []}` for `orders.sync.status`.

## Additional tests beyond the plan list

- `retailerSyncView.test.ts`: `gives each idle outcome and sync phase its own detail sentence`, `states the last successful sync time and the imported count`.
- `RetailerSyncPanel.test.tsx`: failure/rejection of a command, no entry for the retailer, cancelled end reports no import, read failure sentence, host without and with the bridge, unsubscribe on unmount.
- `StoredLoginForm.test.tsx`: failure and rejection show an alert and empty the password.

All data in the tests is synthetic (`SYN-ORDER-*`, `synthetic-user`, `synthetic-pass-0001`).
