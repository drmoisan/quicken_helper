# Per-File Coverage Comparison (remediation cycle 1, merged tree) [P2-T5]

Timestamp: 2026-12-06T01-15
Command: git diff --name-only BASE > SCRATCH/changed.txt; git ls-files --others --exclude-standard -- quicken_helper desktop >> SCRATCH/changed.txt; env -u VIRTUAL_ENV poetry run python SCRATCH/issue-69-coverage-merge.py <worktree> SCRATCH/changed.txt (reads artifacts/python/coverage.json from [P2-T2] and artifacts/typescript/coverage/coverage-summary.json from [P2-T4])
EXIT_CODE: 0
Output Summary:
- BASE = merge base of MERGE_HEAD and HEAD (31e0ea0). File set: production files under quicken_helper/ and desktop/ changed against BASE in the merged working tree (both #65 and #69), plus untracked paths (none).
- 76 production files measured, all PASS (line >= 85%, branch >= 75%); FAILS = 0. Four type-only TypeScript files have no runtime statement and no coverage entry, as in the previous cycle: desktop/main/ports.ts, desktop/shared/ipc/bridge-api.ts, desktop/shared/protocol/v1-order-sync.ts, desktop/shared/protocol/v1-categorize.ts.
- Repo-wide: Python line 99.70% / branch 98.53% (baseline 99.59% / 98.44%); TypeScript line 100.00% / branch 100.00% (baseline 100.00% / 100.00%). No drop.
- No file with a baseline figure is below that figure.

## Files with a Phase 0 baseline figure

| File | Baseline line / branch | Final line / branch | Result |
|---|---|---|---|
| quicken_helper/sidecar/dispatcher.py | 100.00 / 100.00 | 100.00 / 100.00 | PASS |
| quicken_helper/sidecar/context.py | 100.00 / 100.00 | 100.00 / 100.00 | PASS |
| desktop/shared/protocol/v1-methods.ts | 100.00 / 100.00 | 100.00 / 100.00 | PASS |
| desktop/shared/ipc/channels.ts | 100.00 / 100.00 | 100.00 / 100.00 | PASS |
| desktop/preload/create-bridge.ts | 100.00 / 100.00 | 100.00 / 100.00 | PASS |
| desktop/main/ipc-handlers.ts | 100.00 / 100.00 | 100.00 / 100.00 | PASS |
| desktop/main/index.ts | 100.00 / 100.00 | 100.00 / 100.00 | PASS |
| desktop/main/json-rpc-client.ts | 100.00 / 100.00 | 100.00 / 100.00 | PASS |
| desktop/renderer/orders/sources.ts | 100.00 / 100.00 | 100.00 / 100.00 | PASS |

## Files without a pre-change run on this branch (judged against the thresholds)

Every file below 100.00% on either metric (all others are 100.00% / 100.00%):

| File | Line | Branch | Result |
|---|---|---|---|
| quicken_helper/orders/adapters/amazon/columns.py (#65) | 100.00 | 95.45 | PASS |
| quicken_helper/orders/adapters/receipts/parser.py (#69) | 100.00 | 97.50 | PASS |
| quicken_helper/orders/adapters/receipts/reconcile.py (#69) | 98.80 | 89.71 | PASS |

The remaining measured files at 100.00% / 100.00%: desktop/main/notification-forwarder.ts, desktop/main/retailers/ (capture-filter, debugger-capture, login-fill, page-classifier, retailer-profile, retailer-window-options, startup-sync, submit-queue, sync-controller, target-profile, walmart-profile), desktop/renderer/merge/useSidecarTask.ts, desktop/renderer/orders/OrdersView.tsx, desktop/renderer/orders/amazon/ (AmazonImportPanel.tsx, amazonImportApi.ts, amazonImportState.ts), desktop/renderer/orders/receipts/ (ReceiptImportPanel.tsx, receiptImportParams.ts, receiptImportState.ts), desktop/renderer/orders/retailer-sync/ (RetailerSyncPanel.tsx, StoredLoginForm.tsx, retailerSyncView.ts, useRetailerSync.ts), desktop/renderer/orders/target/TargetSyncPanel.tsx, desktop/renderer/orders/walmart/WalmartSyncPanel.tsx, desktop/shared/retailer-sync/ (sync-command.ts, sync-state.ts), quicken_helper/orders/adapters/__init__.py, quicken_helper/orders/adapters/amazon/ (__init__, adapter, charges, errors, mapper, parsing, returns, source), capture_orders.py, not_imported.py, receipts/ (__init__, adapter, amounts, lines, pdf_text, quantities), shape_errors.py, shape_report.py, strict_readers.py, sync_history.py, sync_history_migrations.py, target/ (__init__, adapter, keys, parser), walmart/ (__init__, adapter, keys, parser), quicken_helper/sidecar/ (handlers_orders_amazon, order_sync_handlers, order_sync_login, order_sync_payloads, receipt_handlers), quicken_helper/storage/catalog.py.
