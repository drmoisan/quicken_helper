# Coverage per File ([P6-T3])

Timestamp: 2026-12-06T00-06
Command: sh SCRATCH/issue-69-cov-run.sh (runs python SCRATCH/issue-69-coverage.py --files <every production file this feature added or modified, minus the type-only modules>; --compare phase0 quicken_helper/sidecar/dispatcher.py quicken_helper/sidecar/context.py quicken_helper/storage/catalog.py; --compare phase0-jest <the modified TypeScript files>) over the reports of the pass-3 final gates (`final-qc-pytest.2026-12-06T00-05.md`, `final-qc-jest.2026-12-06T00-05.md`)
EXIT_CODE: 0
Output Summary:
- File set: `git diff --name-status BASE HEAD -- quicken_helper desktop` (BASE = 31e0ea0, merge base with origin/epic/all-in-one-helper-integration) plus `git status --porcelain` (the new `quicken_helper/orders/adapters/shape_errors.py`): 66 production files, of which 4 are type-only and 62 are measured.
- Type-only modules (no runtime statement, no coverage entry; `jest.config.cjs` names the first two as type-only): `desktop/main/ports.ts`, `desktop/shared/ipc/bridge-api.ts`, `desktop/shared/protocol/v1-order-sync.ts`, `desktop/shared/protocol/v1-categorize.ts` (the last was created by the integration-merge resolution to hold the sibling's types moved out of `v1-methods.ts`).
- `--files`: 62 PASS, 0 FAIL (85% line, 75% branch). Every file is at 100% line and 100% branch except `quicken_helper/orders/adapters/receipts/parser.py` (line 100.00%, branch 97.50%) and `quicken_helper/orders/adapters/receipts/reconcile.py` (line 98.80%, branch 89.71%).
- `--compare phase0`: no FAIL line. `dispatcher.py` 100/100 -> 100/100; `context.py` 100/100 -> 100/100; `quicken_helper/storage/catalog.py` 100/100 -> 100/100.
- `--compare phase0-jest`: no FAIL line. `v1-methods.ts`, `channels.ts`, `create-bridge.ts`, `ipc-handlers.ts`, `index.ts`, `json-rpc-client.ts`, `sources.ts` (the [P0-T3] files) and the two further modified files `notification-forwarder.ts` and `useSidecarTask.ts`: each 100/100 -> 100/100.
- Repo-wide: Python line 99.68% (Phase 0 99.59%), branch 98.48% (Phase 0 98.44%); Jest 100/100 (Phase 0 100/100). Attribution in `final-qc-pytest.2026-12-06T00-05.md`.

## Per-file figures (line %, branch %)

| File | Status | Line | Branch |
|---|---|---|---|
| desktop/main/index.ts | M | 100.00 | 100.00 |
| desktop/main/ipc-handlers.ts | M | 100.00 | 100.00 |
| desktop/main/json-rpc-client.ts | M | 100.00 | 100.00 |
| desktop/main/notification-forwarder.ts | M | 100.00 | 100.00 |
| desktop/main/retailers/capture-filter.ts | A | 100.00 | 100.00 |
| desktop/main/retailers/debugger-capture.ts | A | 100.00 | 100.00 |
| desktop/main/retailers/login-fill.ts | A | 100.00 | 100.00 |
| desktop/main/retailers/page-classifier.ts | A | 100.00 | 100.00 |
| desktop/main/retailers/retailer-profile.ts | A | 100.00 | 100.00 |
| desktop/main/retailers/retailer-window-options.ts | A | 100.00 | 100.00 |
| desktop/main/retailers/startup-sync.ts | A | 100.00 | 100.00 |
| desktop/main/retailers/submit-queue.ts | A | 100.00 | 100.00 |
| desktop/main/retailers/sync-controller.ts | A | 100.00 | 100.00 |
| desktop/main/retailers/target-profile.ts | A | 100.00 | 100.00 |
| desktop/main/retailers/walmart-profile.ts | A | 100.00 | 100.00 |
| desktop/preload/create-bridge.ts | M | 100.00 | 100.00 |
| desktop/renderer/merge/useSidecarTask.ts | M | 100.00 | 100.00 |
| desktop/renderer/orders/receipts/ReceiptImportPanel.tsx | A | 100.00 | 100.00 |
| desktop/renderer/orders/receipts/receiptImportParams.ts | A | 100.00 | 100.00 |
| desktop/renderer/orders/receipts/receiptImportState.ts | A | 100.00 | 100.00 |
| desktop/renderer/orders/retailer-sync/RetailerSyncPanel.tsx | A | 100.00 | 100.00 |
| desktop/renderer/orders/retailer-sync/StoredLoginForm.tsx | A | 100.00 | 100.00 |
| desktop/renderer/orders/retailer-sync/retailerSyncView.ts | A | 100.00 | 100.00 |
| desktop/renderer/orders/retailer-sync/useRetailerSync.ts | A | 100.00 | 100.00 |
| desktop/renderer/orders/sources.ts | M | 100.00 | 100.00 |
| desktop/renderer/orders/target/TargetSyncPanel.tsx | A | 100.00 | 100.00 |
| desktop/renderer/orders/walmart/WalmartSyncPanel.tsx | A | 100.00 | 100.00 |
| desktop/shared/ipc/channels.ts | M | 100.00 | 100.00 |
| desktop/shared/protocol/v1-methods.ts | M | 100.00 | 100.00 |
| desktop/shared/retailer-sync/sync-command.ts | A | 100.00 | 100.00 |
| desktop/shared/retailer-sync/sync-state.ts | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/__init__.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/capture_orders.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/not_imported.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/receipts/__init__.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/receipts/adapter.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/receipts/amounts.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/receipts/lines.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/receipts/parser.py | A | 100.00 | 97.50 |
| quicken_helper/orders/adapters/receipts/pdf_text.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/receipts/quantities.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/receipts/reconcile.py | A | 98.80 | 89.71 |
| quicken_helper/orders/adapters/shape_errors.py | A (working tree) | 100.00 | 100.00 |
| quicken_helper/orders/adapters/shape_report.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/strict_readers.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/sync_history.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/sync_history_migrations.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/target/__init__.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/target/adapter.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/target/keys.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/target/parser.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/walmart/__init__.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/walmart/adapter.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/walmart/keys.py | A | 100.00 | 100.00 |
| quicken_helper/orders/adapters/walmart/parser.py | A | 100.00 | 100.00 |
| quicken_helper/sidecar/context.py | M | 100.00 | 100.00 |
| quicken_helper/sidecar/dispatcher.py | M | 100.00 | 100.00 |
| quicken_helper/sidecar/order_sync_handlers.py | A | 100.00 | 100.00 |
| quicken_helper/sidecar/order_sync_login.py | A | 100.00 | 100.00 |
| quicken_helper/sidecar/order_sync_payloads.py | A | 100.00 | 100.00 |
| quicken_helper/sidecar/receipt_handlers.py | A | 100.00 | 100.00 |
| quicken_helper/storage/catalog.py | M | 100.00 | 100.00 |
