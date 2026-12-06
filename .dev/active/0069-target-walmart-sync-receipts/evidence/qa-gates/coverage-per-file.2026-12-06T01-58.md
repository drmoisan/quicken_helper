# Per-File Coverage Comparison (remediation cycle 2, merged tree) [P2-T5]

Timestamp: 2026-12-06T01-58
Command: git diff --name-only BASE -- quicken_helper desktop > SCRATCH/changed2.txt; git ls-files --others --exclude-standard -- quicken_helper desktop >> SCRATCH/changed2.txt; env -u VIRTUAL_ENV poetry run python SCRATCH/issue-69-coverage-merge.py <worktree> SCRATCH/changed2.txt (reads artifacts/python/coverage.json from [P2-T2] and artifacts/typescript/coverage/coverage-summary.json from [P2-T4])
EXIT_CODE: 0
Output Summary:
- BASE = merge base of MERGE_HEAD and HEAD (03a3d8f, which already carries #65). File set: 91 production files under quicken_helper/ and desktop/ that differ from BASE in the merged working tree (the #68 and #69 files), plus untracked paths (none).
- 87 production files measured, all PASS (line >= 85%, branch >= 75%); FAILS = 0. Four type-only TypeScript files have no runtime statement and no coverage entry, as in the previous cycles: desktop/main/ports.ts, desktop/shared/ipc/bridge-api.ts, desktop/shared/protocol/v1-categorize.ts, desktop/shared/protocol/v1-order-sync.ts.
- Repo-wide: Python 99.73% for lines / 98.61% for branches (baseline 99.59% / 98.44%); TypeScript 100.00% / 100.00% (baseline 100.00% / 100.00%). No drop.
- No file with a baseline figure is below that figure.
- Files this cycle edits are marked with (E).

## Files with a Phase 0 baseline figure

| File | Baseline line / branch | Final line / branch | Result |
|---|---|---|---|
| quicken_helper/sidecar/dispatcher.py (E) | 100.00 / 100.00 | 100.00 / 100.00 | PASS |
| quicken_helper/sidecar/context.py (E) | 100.00 / 100.00 | 100.00 / 100.00 | PASS |
| desktop/shared/protocol/v1-methods.ts (E) | 100.00 / 100.00 | 100.00 / 100.00 | PASS |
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
| quicken_helper/orders/adapters/receipts/parser.py (#69) | 100.00 | 97.50 | PASS |
| quicken_helper/orders/adapters/receipts/reconcile.py (#69) | 98.80 | 89.71 | PASS |
| quicken_helper/splits/components.py (#68) | 100.00 | 95.00 | PASS |

Other edited files: quicken_helper/storage/catalog.py (E) 100.00 / 100.00 PASS; desktop/renderer/merge/useSidecarTask.ts (E) 100.00 / 100.00 PASS.

The remaining measured files at 100.00% / 100.00%: desktop/main/notification-forwarder.ts, desktop/main/retailers/ (capture-filter, debugger-capture, login-fill, page-classifier, retailer-profile, retailer-window-options, startup-sync, submit-queue, sync-controller, target-profile, walmart-profile), desktop/renderer/app.tsx, desktop/renderer/orders/receipts/ (ReceiptImportPanel.tsx, receiptImportParams.ts, receiptImportState.ts), desktop/renderer/orders/retailer-sync/ (RetailerSyncPanel.tsx, StoredLoginForm.tsx, retailerSyncView.ts, useRetailerSync.ts), desktop/renderer/orders/target/TargetSyncPanel.tsx, desktop/renderer/orders/walmart/WalmartSyncPanel.tsx, desktop/renderer/review/ (CategoryEditor.tsx, ReviewRow.tsx, ReviewView.tsx, TagEditor.tsx, reviewFormat.ts, reviewReducer.ts), desktop/shared/protocol/v1-review.ts, desktop/shared/retailer-sync/ (sync-command.ts, sync-state.ts), quicken_helper/orders/adapters/ (__init__, capture_orders, not_imported, shape_errors, shape_report, strict_readers, sync_history, sync_history_migrations, receipts/ __init__ adapter amounts lines pdf_text quantities, target/ __init__ adapter keys parser, walmart/ __init__ adapter keys parser), quicken_helper/sidecar/ (handlers_review, order_sync_handlers, order_sync_login, order_sync_payloads, payloads_review, receipt_handlers), quicken_helper/splits/ (__init__, allocation, builder, errors, fingerprint, flags, memo, migrations, model, reconcile, repository, review_records, service, upstream).
