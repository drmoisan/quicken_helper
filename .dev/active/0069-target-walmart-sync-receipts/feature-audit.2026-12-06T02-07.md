# Feature Audit: Target and Walmart Session Sync and Receipt Import (#69)

---

**Audit Date:** 2026-12-06
**Feature Folder:** `.dev/active/0069-target-walmart-sync-receipts`
**Base Branch:** `origin/epic/all-in-one-helper-integration`
**Head Branch:** `feature/target-walmart-sync-receipts-69-r4`
**Work Mode:** `full-feature`
**Audit Type:** R4 re-audit after remediation cycle 2 (merge of sibling #68 with a union resolution of 13 conflicted files); epic #62 child 7, fast mode, `child_ci: integration_only`, review mode concurrent

---

## Scope and Baseline

- **Base branch:** `origin/epic/all-in-one-helper-integration` at `337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c`
- **Head branch/commit:** `feature/target-walmart-sync-receipts-69-r4` (commit `3530b2d563c6cf5874592f98fb308f087875d41c`; no pull request and no workflow run)
- **Merge base:** `337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c` (equal to the base tip)
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-06 02:03:25 UTC for head `3530b2d`; current) and `git diff 337f4eb..3530b2d` (292 files)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `evidence/baseline/*`; merged-tree final QA `evidence/qa-gates/final-qc-python-static.2026-12-06T01-55.md`, `final-qc-typescript-static.2026-12-06T01-56.md`, `final-qc-pytest.2026-12-06T01-56.md` (3761 passed), `final-qc-jest.2026-12-06T01-57.md` (1067 passed), `coverage-per-file.2026-12-06T01-58.md`, `scope-check.2026-12-06T01-58.md`, `privacy-tree-scan.2026-12-06T02-01.md`, `self-review.2026-12-06T02-02.md`; `evidence/remediation-baseline/merge-inventory.2026-12-06T01-45.md`; `evidence/other/merge-staging.2026-12-06T01-59.md`, `ac-verification.2026-12-06T00-20.md`, `pr-statements.2026-12-06T00-10.md`, `task-check.*`; the earlier reviews `feature-audit.2026-12-06T00-39.md` (head `1056fe6`) and `feature-audit.2026-12-06T01-35.md` (head `01b2fba`)
  - Additional evidence: reviewer re-read of both coverage files (totals and per-file figures equal the evidence; freshness check 0 newer source files); reviewer privacy scan in range mode `337f4eb` to `3530b2d` (EXIT 0, all rules 0); `git diff --name-only 01b2fba 3530b2d` intersected with the branch file list (the source and test files that changed are the union files only, so every other #69 file, including every #69-only test module named below, equals the content verified at `01b2fba`); full diffs of the union files against the base tip
- **Feature folder used:** `.dev/active/0069-target-walmart-sync-receipts`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (105 criteria, IDs S-SES-1 to S-QA-2 as assigned by the plan's `## Acceptance Traceability`) and `user-story.md` `## Acceptance Criteria` (44 criteria, U-F1-1 to U-F7-5)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources.
- **Scope note:** OD-25 (report and skip) is applied in spec 0.2, the user story, and the plan; the criteria are evaluated in that form. No acceptance criterion depends on a CI run; the CI-dependent items are in the spec's `## Definition of Done`, outside `## Acceptance Criteria`, and are pending integration CI. Live-site correctness is excluded by spec D5. The reviewer did not re-run the suites; test results are read from the merged-tree final-QC artifacts, which the coverage-file freshness check ties to the reviewed head. The #65 and #68 acceptance criteria are outside this audit; the reviewer confirmed only that the merge did not remove or alter #65 or #68 behavior (no #65 or #68 source or test path is in the branch diff).

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0069-target-walmart-sync-receipts/spec.md` — 105 criteria in 11 groups
- `.dev/active/0069-target-walmart-sync-receipts/user-story.md` — 44 criteria in 7 flows

### From spec.md

1. S-SES-1 to S-SES-9: session partitions, window options, permission and window-open handlers, navigation guard, user and start-up triggers, no timer-started sync.
2. S-SM-1 to S-SM-15: reducer transitions, unlisted pairs, `publish_status`, origin-dependent pauses, `show_window_requested`, resume, paused-state inactivity, retailer independence, settle and submit outcomes, -32007 retry, -32004 mapping, error restart and cancel, `classifyPage` results and precedence.
3. S-CAP-1 to S-CAP-5: capture filter and body request, envelope fields, capture limits, identifier validation, profile validation.
4. S-LOG-1 to S-LOG-11: status defaults, `set_login`, `clear_login`, no secret in renderer results, `login_secret`, main-only set, fill preconditions, `insertText` only, no click or submit and once per entry, no fill in `challenge_shown` and late-secret discard, log capture.
5. S-ADP-1 to S-ADP-13: Decimal mapping, `parse_float`, strict-reader errors, html block count, unknown-shape task failure, shape report content and location, not-imported orders, sync start date, idempotent submit, sync-history row, protocol conformance, fee mapping.
6. S-RCP-1 to S-RCP-22: losslessness, classification, amount token, kinds, count and pack markers, weighed lines, reconciliation, 0.01 difference, ambiguity, equivalent interpretations, missing lines and cap, flagged receipts, deposits, R9 mapping, merchant and date, not-imported receipts, identifier, no float, legitimate receipts stored.
7. S-PDF-1 to S-PDF-6: text cap, base64 and PDF caps, `extract_text`, PDF failure reasons, `pypdf` import scan, receipt log capture.
8. S-PRO-1 to S-PRO-9: schemas and examples, handshake, unchanged existing contracts, method-name sets, renderer allowlist, dispatcher messages, -32602, -32002, submit payload content.
9. S-IPC-1 to S-IPC-6: sender check, command validation, bridge members and guards, status guard, existing handlers, layer rules.
10. S-REN-1 to S-REN-7: source registry entries, view mapping, panel sentences, status re-read and not-imported list, stored-login form, receipt params, receipt reducer and views.
11. S-QA-1, S-QA-2: synthetic fixtures with reserved hosts; per-file coverage.

### From user-story.md

1. U-F1-1 to U-F1-11: first sync with login.
2. U-F2-1 to U-F2-5: optional stored login.
3. U-F3-1 to U-F3-6: challenge pause.
4. U-F4-1 to U-F4-7: start-up sync.
5. U-F5-1 to U-F5-7: receipt paste.
6. U-F6-1 to U-F6-3: receipt PDF.
7. U-F7-1 to U-F7-5: receipt that is not imported.

---

## Acceptance Criteria Evaluation

All tests named below were located in the tree at `1056fe6` by the first review and confirmed at `01b2fba` by the second; their files are unchanged at `3530b2d` except the union test files, whose merge changes against the base tip are additive (literal counts, added method, migration-package, and panel entries). Pass results are from the merged-tree runs `final-qc-pytest.2026-12-06T01-56.md` (3761 passed, 0 failed) and `final-qc-jest.2026-12-06T01-57.md` (1067 passed, 0 failed). The verification-command column names the runs by their short prefix. The sync-history migration criterion (S-ADP-11) is additionally confirmed by `test_storage_catalog.py` and `test_storage_selection.py`, which assert the `quicken_helper.orders.adapters` version 1 migration beside the #68 splits package.

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| S-SES-1 | Retailer window options (S1) | PASS | `tests/desktop/main/retailers/retailer-window-options.test.ts`; `index.ts` builds windows with `buildRetailerWindowOptions(retailerSession)` | `final-qc-jest` | |
| S-SES-2 | Partition names and `session.fromPartition` wiring | PASS | `profiles name their partitions`; `requests each retailer partition by its profile name` (`index.test.ts`) | `final-qc-jest` | |
| S-SES-3 | Permission handlers deny | PASS | `retailer-window-options.test.ts`; `index.ts` installs `denyPermissionRequest` and `denyPermissionCheck` | `final-qc-jest` | |
| S-SES-4 | Window-open handler denies | PASS | `retailer-window-options.test.ts`; `contents.setWindowOpenHandler(denyWindowOpen)` | `final-qc-jest` | |
| S-SES-5 | Navigation guard | PASS | `retailer-window-options.test.ts` | `final-qc-jest` | |
| S-SES-6 | `start` dispatches user origin to the named retailer | PASS | `start dispatches user origin to the named retailer only`; `ipc-handlers.ts` `applyRetailerCommand` | `final-qc-jest` | |
| S-SES-7 | Start-up dispatch by `last_success_at` | PASS | `startup-sync.test.ts` | `final-qc-jest` | |
| S-SES-8 | At most once per run; nothing on status failure | PASS | `startup-sync.test.ts` | `final-qc-jest` | |
| S-SES-9 | No timer-started sync | PASS | `startup-sync.test.ts` (fake scheduler) | `final-qc-jest` | |
| S-SM-1 | Transition table | PASS | `tests/desktop/shared/retailer-sync/sync-state.test.ts` | `final-qc-jest` | |
| S-SM-2 | Unlisted pairs unchanged | PASS | `sync-state.test.ts` | `final-qc-jest` | |
| S-SM-3 | `publish_status` on each change | PASS | `sync-state.test.ts` | `final-qc-jest` | |
| S-SM-4 | User-origin pauses show the window | PASS | `sync-state.test.ts` | `final-qc-jest` | |
| S-SM-5 | Start-up-origin pauses do not show the window | PASS | `sync-state.test.ts`; `startup origin pauses without show_window` | `final-qc-jest` | |
| S-SM-6 | `show_window_requested` in a hidden pause | PASS | `sync-state.test.ts` | `final-qc-jest` | |
| S-SM-7 | Resume only on order history | PASS | `sync-state.test.ts` | `final-qc-jest` | |
| S-SM-8 | No action while paused | PASS | `sync-controller.test.ts`, `submit-queue.test.ts` | `final-qc-jest` | |
| S-SM-9 | Retailer independence | PASS | `sync-controller.test.ts` | `final-qc-jest` | |
| S-SM-10 | Settle and timeout outcomes | PASS | `sync-state.test.ts` | `final-qc-jest` | |
| S-SM-11 | -32007 retry and exhaustion | PASS | `submit-queue.test.ts`, `sync-controller.test.ts` | `final-qc-jest` | |
| S-SM-12 | -32004 to `unknown_shape`; others to `sidecar_unavailable` | PASS | `submit-queue.test.ts`, `sync-controller.test.ts` | `final-qc-jest` | |
| S-SM-13 | Restart from `error`; cancel to `idle(cancelled)` | PASS | `sync-state.test.ts` | `final-qc-jest` | |
| S-SM-14 | `classifyPage` results | PASS | `page-classifier.test.ts` | `final-qc-jest` | |
| S-SM-15 | `classifyPage` precedence | PASS | `challenge wins over login` (`page-classifier.test.ts`) | `final-qc-jest` | |
| S-CAP-1 | Capture filter and body request | PASS | `capture-filter.test.ts`, `debugger-capture.test.ts` | `final-qc-jest` | |
| S-CAP-2 | Envelope holds `kind`, `rule`, `body` only | PASS | `capture-filter.test.ts`, `debugger-capture.test.ts` | `final-qc-jest` | |
| S-CAP-3 | Capture limits end in `error(capture_limit_exceeded)` with no submit | PASS | `capture limit ends in error and sends no submit` (`sync-controller.test.ts`); buffer test | `final-qc-jest` | |
| S-CAP-4 | Identifier pattern; rejected value in no `load_url` | PASS | `rejected identifier appears in no load_url`; `retailer-profile.test.ts` | `final-qc-jest` | |
| S-CAP-5 | Profile validation | PASS | `retailer-profile.test.ts` | `final-qc-jest` | |
| S-LOG-1 | Status defaults | PASS | `test_status_defaults_with_empty_settings_and_store` | `final-qc-pytest` | |
| S-LOG-2 | `set_login` writes opt-in and both keys for one retailer | PASS | `test_set_login_updates_store_password_and_writes_both_keys_for_named_retailer_only`; `order_sync_login.store_login` | `final-qc-pytest` | Opt-in stays on after a vault failure (code review, Minor) |
| S-LOG-3 | `clear_login` | PASS | `test_clear_login_turns_store_password_off_and_succeeds_when_empty` | `final-qc-pytest` | |
| S-LOG-4 | No secret in renderer-callable results | PASS | `test_renderer_callable_results_hold_no_secret` | `final-qc-pytest` | |
| S-LOG-5 | `login_secret` enabled and disabled cases | PASS | `test_login_secret_disabled_enabled_and_missing_value`; `read_login` | `final-qc-pytest` | |
| S-LOG-6 | Main-only set and -32601 | PASS | `channels.test.ts`; `rejects a method outside the allowlist with -32601`; `MAIN_ONLY_METHODS` | `final-qc-jest` | |
| S-LOG-7 | Fill preconditions | PASS | `login-fill.test.ts`; `preconditionsHold` | `final-qc-jest` | |
| S-LOG-8 | Secret only to `insertText`; constant locator | PASS | `login-fill.test.ts`; `LOCATOR_SCRIPT` and `PASSWORD_FOCUS_SCRIPT` are constants | `final-qc-jest` | |
| S-LOG-9 | No click, key, or submit; once per entry | PASS | `login-fill.test.ts`, `sync-state.test.ts` | `final-qc-jest` | |
| S-LOG-10 | No fill in `challenge_shown`; late secret discarded | PASS | `login-fill.test.ts` | `final-qc-jest` | |
| S-LOG-11 | Log capture holds no secret or body | PASS | `test_handlers_log_no_secret_or_body`; `logs no user name or password`; `logs hold no capture body` | `final-qc-pytest`, `final-qc-jest` | |
| S-ADP-1 | Parsers map to Decimal values | PASS | `test_valid_capture_maps_to_orders_with_decimal_amounts`, `test_json_capture_maps_to_orders_with_decimal_amounts` | `final-qc-pytest` | |
| S-ADP-2 | `parse_float=Decimal` | PASS | `test_strict_readers.py` | `final-qc-pytest` | |
| S-ADP-3 | `UnknownShapeError` cases | PASS | `test_strict_readers.py`, `test_shape_errors.py` | `final-qc-pytest` | |
| S-ADP-4 | HTML block count | PASS | `test_html_capture_with_zero_or_several_blocks_raises` | `final-qc-pytest` | |
| S-ADP-5 | Unknown shape fails the task and stores nothing | PASS | `test_submit_unknown_shape_fails_task_and_stores_nothing`; `handle_sync_submit` parses before import | `final-qc-pytest` | |
| S-ADP-6 | Shape report content | PASS | `test_shape_report.py` | `final-qc-pytest` | |
| S-ADP-7 | Shape report location | PASS | `test_submit_unknown_shape_fails_task_and_stores_nothing`; `_submit_failure` returns `{retailer, reason, rule}` only | `final-qc-pytest` | |
| S-ADP-8 | Unreconciled order reported, others stored | PASS | `test_submit_reports_unreconciled_order_and_stores_the_rest`; `test_failed_check_becomes_entry_with_stated_amounts` | `final-qc-pytest` | OD-25 |
| S-ADP-9 | Sync start date and default | PASS | `test_submit_skips_orders_before_start_date_default` | `final-qc-pytest` | |
| S-ADP-10 | Idempotent submit | PASS | `test_submit_twice_creates_no_additional_order` | `final-qc-pytest` | |
| S-ADP-11 | Sync-history success and failure columns | PASS | `test_sync_history.py`; `test_submit_history_success_and_failure`, `test_status_returns_last_not_imported_entries` | `final-qc-pytest` | |
| S-ADP-12 | `OrderSourceAdapter` conformance | PASS | three `test_adapter_satisfies_order_source_adapter_protocol` tests; Pyright strict 0 errors | `final-qc-pytest`, `final-qc-python-static` | |
| S-ADP-13 | Tip, bag fee, deposit into `fees`; stored | PASS | `test_tip_bag_fee_and_deposit_map_into_fees_and_reconcile`; `test_tip_bag_fee_and_deposit_orders_are_stored_with_fees` (Target, Walmart) | `final-qc-pytest` | Storage test added in Phase 6 |
| S-RCP-1 | Losslessness (property test) | PASS | `test_receipt_lines.py` | `final-qc-pytest` | |
| S-RCP-2 | Classification preserves lines | PASS | `test_receipt_lines.py` | `final-qc-pytest` | |
| S-RCP-3 | Amount token rule | PASS | `test_receipt_amounts.py` | `final-qc-pytest` | |
| S-RCP-4 | R3 kinds and order | PASS | `test_receipt_lines.py` | `final-qc-pytest` | |
| S-RCP-5 | Count markers accepted | PASS | `test_receipt_quantities.py`, `test_receipt_reconcile.py` | `final-qc-pytest` | |
| S-RCP-6 | Count marker rejected | PASS | `test_receipt_quantities.py` | `final-qc-pytest` | |
| S-RCP-7 | Pack markers | PASS | `test_receipt_quantities.py`, `test_receipt_parser.py` | `final-qc-pytest` | |
| S-RCP-8 | Weighed lines | PASS | `test_receipt_quantities.py` | `final-qc-pytest` | |
| S-RCP-9 | Reconciled receipt imported | PASS | `test_receipt_reconcile.py`, `test_receipt_parser.py` | `final-qc-pytest` | |
| S-RCP-10 | 0.01 difference flagged | PASS | `test_receipt_reconcile.py` | `final-qc-pytest` | |
| S-RCP-11 | Ambiguous marker flagged | PASS | `test_receipt_reconcile.py` | `final-qc-pytest` | |
| S-RCP-12 | Equivalent interpretations accepted | PASS | `test_receipt_reconcile.py` | `final-qc-pytest` | |
| S-RCP-13 | Missing lines and interpretation cap | PASS | `test_receipt_reconcile.py` | `final-qc-pytest` | |
| S-RCP-14 | Flagged receipt lines and quantities | PASS | `test_receipt_parser.py` | `final-qc-pytest` | |
| S-RCP-15 | Deposit lines | PASS | `test_receipt_parser.py` | `final-qc-pytest` | |
| S-RCP-16 | R9 mapping | PASS | `test_tax_fee_tip_deposit_and_discount_sums`; `test_legitimate_receipts_map_to_reconciled_orders` | `final-qc-pytest` | |
| S-RCP-17 | Merchant rule | PASS | `test_receipt_parser.py` | `final-qc-pytest` | |
| S-RCP-18 | Purchase-date rule | PASS | `test_receipt_parser.py` | `final-qc-pytest` | |
| S-RCP-19 | Flagged or failing receipt not stored, reported | PASS | `test_flagged_receipt_is_reported_not_built`, `test_zero_total_receipt_reports_positivity`, `test_flagged_receipt_is_not_imported_and_reported`, `test_merchant_or_date_missing_is_not_imported` | `final-qc-pytest` | OD-25 |
| S-RCP-20 | Stable identifier; idempotent | PASS | `test_order_identifier_is_stable_and_content_derived`; `test_same_text_twice_creates_no_additional_order` | `final-qc-pytest` | |
| S-RCP-21 | No `float` | PASS | `test_adapters_use_no_float` | `final-qc-pytest` | |
| S-RCP-22 | Legitimate receipts stored; story amounts | PASS | `test_story_receipt_maps_to_reconciled_order`; `test_text_import_stores_story_order`; `test_legitimate_receipts_are_imported_and_stored` | `final-qc-pytest` | Storage test added in Phase 6 |
| S-PDF-1 | Text cap before any task | PASS | `test_oversize_text_starts_no_task`; payload tests | `final-qc-pytest` | |
| S-PDF-2 | Base64 and PDF caps | PASS | `test_sidecar_order_sync_payloads.py`; `test_pdf_decoded_cap_and_non_strict_base64` | `final-qc-pytest` | |
| S-PDF-3 | `extract_text` | PASS | `test_receipt_pdf_text.py` (in-memory PDF) | `final-qc-pytest` | |
| S-PDF-4 | PDF failure reasons, nothing stored | PASS | `test_pdf_failures_fail_task_with_reason_and_store_nothing` | `final-qc-pytest` | |
| S-PDF-5 | Only `pdf_text.py` imports `pypdf` | PASS | `test_pypdf_imported_only_by_pdf_text` | `final-qc-pytest` | |
| S-PDF-6 | Receipt log capture | PASS | `test_receipt_import_logs_no_text_or_base64` | `final-qc-pytest` | |
| S-PRO-1 | Schemas and examples validate on both sides | PASS | `test_sidecar_contract.py`, `protocol-v1.contract.test.ts` | `final-qc-pytest`, `final-qc-jest` | |
| S-PRO-2 | Handshake lists methods; protocol `1.0` | PASS | `test_handshake_lists_sorted_d3_methods` (51 sorted names incl. `orders.amazon.import` and the seven `review.*` methods), `test_sidecar_contract.py` | `final-qc-pytest` | Pin re-derived on the tree merged with #68 |
| S-PRO-3 | Existing contracts byte-identical | PASS | reviewer `git diff --numstat 337f4eb..HEAD -- contracts`: 20 added files, 0 deleted lines; #65 and #68 contract files unchanged | `git diff` | |
| S-PRO-4 | `METHOD_NAMES` and `D3_METHODS` sets | PASS | `METHOD_NAMES lists the fifty-one v1 methods`; `D3_METHODS` in `sidecar_harness.py` (51); 51 method schemas in the tree | `final-qc-pytest`, `final-qc-jest` | |
| S-PRO-5 | Renderer allowlist | PASS | `isAllowedMethod accepts every allowlisted method` (46 = 51 minus 5 main-only); `protocol-v1.contract.test.ts` pins the five main-only names | `final-qc-jest` | |
| S-PRO-6 | Dispatcher messages validate | PASS | `test_sidecar_contract.py` | `final-qc-pytest` | |
| S-PRO-7 | -32602 with `param` and `reason` | PASS | `test_sidecar_order_sync_payloads.py` | `final-qc-pytest` | |
| S-PRO-8 | -32002 per method | PASS | `test_each_method_returns_invalid_state_when_dependency_unavailable`; `test_receipt_dependency_unavailable_returns_invalid_state` | `final-qc-pytest` | |
| S-PRO-9 | Submit payload content | PASS | `test_submit_progress_holds_counts_and_finished_holds_counts_and_report` | `final-qc-pytest` | |
| S-IPC-1 | Sender checked first | PASS | `ipc-handlers.retailer-sync.test.ts`; handler order in `ipc-handlers.ts` | `final-qc-jest` | |
| S-IPC-2 | Command validation | PASS | `ipc-handlers.retailer-sync.test.ts` | `final-qc-jest` | |
| S-IPC-3 | Bridge members and guards | PASS | `create-bridge.test.ts`, `sync-command.test.ts` | `final-qc-jest` | |
| S-IPC-4 | Status guard rejects extra keys | PASS | `sync-command.test.ts`, `create-bridge.test.ts` | `final-qc-jest` | |
| S-IPC-5 | Existing handlers unchanged | PASS | existing untrusted-sender tests in `ipc-handlers.test.ts` | `final-qc-jest` | |
| S-IPC-6 | Layer rules | PASS | `npm run lint:arch` 0 violations; `retailer-source-scan.test.ts` | `final-qc-typescript-static`, `final-qc-jest` | |
| S-REN-1 | Source registry entries | PASS | `sources.retailers.test.ts`, `sources.receipts.test.ts`; `ORDER_SOURCES ships the Amazon, Target, Walmart, and receipt sources` | `final-qc-jest` | Union with the #65 Amazon entry; unchanged by the #68 merge |
| S-REN-2 | View mapping | PASS | `retailerSyncView.test.ts` | `final-qc-jest` | |
| S-REN-3 | Panel sentences per state | PASS | `RetailerSyncPanel.test.tsx` | `final-qc-jest` | |
| S-REN-4 | Status display and re-read | PASS | `RetailerSyncPanel.test.tsx` (`lists each not-imported order with its reason and stated amounts`) | `final-qc-jest` | |
| S-REN-5 | Stored-login form | PASS | `StoredLoginForm.test.tsx` | `final-qc-jest` | |
| S-REN-6 | Receipt params | PASS | `receiptImportParams.test.ts`, `ReceiptImportPanel.test.tsx` | `final-qc-jest` | |
| S-REN-7 | Receipt reducer and views | PASS | `receiptImportState.test.ts`, `ReceiptImportPanel.test.tsx` | `final-qc-jest` | |
| S-QA-1 | Synthetic fixtures, reserved hosts | PASS | `test_order_examples_are_synthetic_and_use_reserved_hosts`; privacy range scan `337f4eb..3530b2d` EXIT 0; `privacy-tree-scan.2026-12-06T02-01.md` | `final-qc-pytest`; reviewer scan | Owner-pattern leg of the CI job is a Definition of Done item, pending integration CI |
| S-QA-2 | Per-file coverage | PASS | reviewer re-read: 62 of 62 executable changed production files at or above 85% / 75% (31 Python, 31 TypeScript) | `coverage-per-file.2026-12-06T01-58.md` | |
| U-F1-1 | Panels in the registry, `idle` with `Sync now` | PASS | `sources.retailers.test.ts`; `RetailerSyncPanel.test.tsx` | `final-qc-jest` | |
| U-F1-2 | `Sync now` sends `start`; `syncing` shown | PASS | `RetailerSyncPanel.test.tsx` | `final-qc-jest` | |
| U-F1-3 | Login pause shows window (user origin) | PASS | `sync-state.test.ts`, `sync-controller.test.ts` | `final-qc-jest` | |
| U-F1-4 | No action during login pause | PASS | `sync-controller.test.ts` | `final-qc-jest` | |
| U-F1-5 | Resume hides window | PASS | `sync-state.test.ts`, `sync-controller.test.ts` | `final-qc-jest` | |
| U-F1-6 | Success display; stored from sync start | PASS | `test_submit_imports_and_reports_counts`; `successful submit publishes idle with time and imported count`; `shows the last sync time and imported count` | `final-qc-pytest`, `final-qc-jest` | |
| U-F1-7 | Second sync adds no order | PASS | `test_submit_twice_creates_no_additional_order` | `final-qc-pytest` | |
| U-F1-8 | Retailer independence | PASS | `sync-controller.test.ts` | `final-qc-jest` | |
| U-F1-9 | Unknown shape error display | PASS | `RetailerSyncPanel.test.tsx`; `test_submit_unknown_shape_fails_task_and_stores_nothing` | `final-qc-jest`, `final-qc-pytest` | |
| U-F1-10 | No preload; no content in status | PASS | `creates retailer windows hidden with buildRetailerWindowOptions and no preload`; `published status passes isRetailerSyncStatus and holds no URL or body` | `final-qc-jest` | |
| U-F1-11 | Not-imported synced order listed | PASS | `test_submit_reports_unreconciled_order_and_stores_the_rest`; `lists each not-imported order with its reason and stated amounts` | `final-qc-pytest`, `final-qc-jest` | |
| U-F2-1 | Option off with nothing stored | PASS | `test_status_defaults_with_empty_settings_and_store`; `StoredLoginForm.test.tsx` | `final-qc-pytest`, `final-qc-jest` | |
| U-F2-2 | Store turns option on for one retailer; password not shown | PASS | `test_set_login_updates_store_password_and_writes_both_keys_for_named_retailer_only`; `StoredLoginForm.test.tsx` | `final-qc-pytest`, `final-qc-jest` | |
| U-F2-3 | Fill once on a visible login page | PASS | `login-fill.test.ts` | `final-qc-jest` | |
| U-F2-4 | Nothing inserted when off or off-host | PASS | `login-fill.test.ts`; `read_login` returns `None` when the opt-in is off | `final-qc-jest` | `isFillOffered` is always true; the secret reply gates the insert (code review, Minor) |
| U-F2-5 | Clear removes both and turns option off | PASS | `test_clear_login_turns_store_password_off_and_succeeds_when_empty` | `final-qc-pytest` | |
| U-F3-1 | Challenge pause shows window (user origin) | PASS | `sync-state.test.ts`; `page-classifier.test.ts` | `final-qc-jest` | |
| U-F3-2 | No action during challenge pause | PASS | `sync-controller.test.ts` (fake scheduler) | `final-qc-jest` | |
| U-F3-3 | Challenge wins over login | PASS | `challenge wins over login` | `final-qc-jest` | |
| U-F3-4 | Resume after challenge | PASS | `sync-state.test.ts`, `sync-controller.test.ts` | `final-qc-jest` | |
| U-F3-5 | Other retailer unaffected | PASS | `sync-controller.test.ts` | `final-qc-jest` | |
| U-F3-6 | Cancel or close returns `idle(cancelled)` | PASS | `sync-state.test.ts`; `index.ts` close handler dispatches `window_closed` | `final-qc-jest` | |
| U-F4-1 | Start-up sync per recorded success | PASS | `startup-sync.test.ts` | `final-qc-jest` | |
| U-F4-2 | Valid session completes without window | PASS | `startup sync with a valid session completes without showing the window` | `final-qc-jest` | |
| U-F4-3 | Start-up login pause offers `Show window` | PASS | `startup origin pauses without show_window`; `retailerSyncView.test.ts` | `final-qc-jest` | |
| U-F4-4 | Start-up challenge pause offers `Show window` | PASS | same | `final-qc-jest` | |
| U-F4-5 | `Show window` keeps the status | PASS | `Show window sends show_window and keeps the status` | `final-qc-jest` | |
| U-F4-6 | No timer-started sync | PASS | `startup-sync.test.ts` | `final-qc-jest` | |
| U-F4-7 | Busy sidecar: wait and retry | PASS | `submit-queue.test.ts` | `final-qc-jest` | |
| U-F5-1 | Receipt panel fields | PASS | `renders the text area, file input, fields, and Import`; `sources.receipts.test.ts` | `final-qc-jest` | |
| U-F5-2 | Story receipt imported with nine lines | PASS | `test_story_receipt_is_parsed`; `test_text_import_stores_story_order` | `final-qc-pytest` | |
| U-F5-3 | Story item quantities and deposit link | PASS | `test_story_receipt_is_parsed`; `test_text_import_stores_story_order` | `final-qc-pytest` | |
| U-F5-4 | Story order amounts | PASS | `test_story_receipt_maps_to_reconciled_order`; `test_text_import_stores_story_order` | `final-qc-pytest` | |
| U-F5-5 | Field overrides | PASS | `test_merchant_and_date_params_override_text`; `ReceiptImportPanel.test.tsx` | `final-qc-pytest`, `final-qc-jest` | |
| U-F5-6 | Second import adds no order | PASS | `test_same_text_twice_creates_no_additional_order` | `final-qc-pytest` | |
| U-F5-7 | Text cap `too_large` | PASS | `test_text_cap_reason_too_large`; `test_oversize_text_starts_no_task`; `too_large text shows the failed state` | `final-qc-pytest`, `final-qc-jest` | |
| U-F6-1 | PDF import equals text import | PASS | `test_pdf_import_equals_text_import`; `ReceiptImportPanel.test.tsx` | `final-qc-pytest`, `final-qc-jest` | |
| U-F6-2 | PDF caps in panel and sidecar | PASS | `rejects an oversize file before reading it`; `test_pdf_decoded_cap_and_non_strict_base64` | `final-qc-jest`, `final-qc-pytest` | |
| U-F6-3 | PDF failure reasons in `failed` state | PASS | `test_pdf_failures_fail_task_with_reason_and_store_nothing`; `failed view shows the pdf reason` | `final-qc-pytest`, `final-qc-jest` | |
| U-F7-1 | `SUBTOTAL 6.50` not imported | PASS | `test_changed_subtotal_is_unreconciled_with_quantity_one`; `test_flagged_receipt_is_not_imported_and_reported` | `final-qc-pytest` | |
| U-F7-2 | Ambiguous marker not imported | PASS | `test_marker_fitting_above_and_below_is_ambiguous`; `test_ambiguous_or_missing_line_receipt_is_not_imported` | `final-qc-pytest` | Import-level test added in Phase 6 |
| U-F7-3 | Missing subtotal or total not imported | PASS | `test_missing_subtotal_and_missing_total_flags`; `test_ambiguous_or_missing_line_receipt_is_not_imported` | `final-qc-pytest` | Import-level test added in Phase 6 |
| U-F7-4 | No flagged receipt stored; merchant and date flags | PASS | `test_flagged_receipt_is_reported_not_built`; `test_merchant_or_date_missing_is_not_imported` | `final-qc-pytest` | |
| U-F7-5 | `not_imported` view; no prompt | PASS | `not_imported view shows the reason, flags, stated amounts, and every line`; `no dialog or prompt is opened during an import` | `final-qc-jest` | |

---

## Summary

**Overall Feature Readiness:** READY

**Criteria summary:**
- **PASS:** 149 criteria
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None in `## Acceptance Criteria`. Outside it, four spec Definition of Done items are open: `Desktop packaging smoke` with `pypdf` and `Privacy scan` on the pull request head (pending integration CI), and the pull request body statements of `pypdf` and risk K1 (no child pull request in fast mode; drafted in `evidence/other/pr-statements.2026-12-06T00-10.md`).

**Recommended follow-up verification steps:**

1. On the integration pull request, confirm `Desktop packaging smoke`, `Privacy scan`, `Postgres integration (Linux)` (adapters and splits migrations), and `CI Required Gate`, include the drafted `pypdf` and K1 statements in the pull request body, and check the four Definition of Done items.
2. Decide the two Minor code-review items (`isFillOffered` semantics; opt-in left on after a vault failure in `set_login`).

**Merge resolution (remediation cycle 2):** the union keeps the #65 Amazon, the #68 split builder, and the #69 Target, Walmart, and receipt registrations, services, storage migrations, protocol methods, sources, and tests; #65 and #68 code is unchanged; `MIGRATION_PROVIDERS` lists five providers and the run order is computed by `MigrationRegistry.ordered` independently of tuple order; the count pins (57 schema files, 51 methods, allowlist 46, 24 sidecar modules, 5 migration providers) equal the tree. No acceptance criterion changed state as a result of the merge.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files.
- Criteria evaluated as **PARTIAL**, **FAIL**, or **UNVERIFIED** stay unchecked with the gap recorded above.

No item is newly checked off by this review. The 149 items evaluated as PASS were already checked and are confirmed at `3530b2d` (`spec.md` and `user-story.md` are unchanged since `01b2fba`; reviewer count of the `## Acceptance Criteria` sections: spec 105 of 105, user story 44 of 44). No source file was edited by this review.

The Definition of Done and Seeded Test Conditions checkboxes of `spec.md` are outside `## Acceptance Criteria`. Definition of Done: 7 of 11 checked; the four unchecked items (pending integration CI or the integration pull request body) are listed in the Summary and are not blocking for this child. `spec.md` holds 4 unchecked checkboxes in total, all in the Definition of Done; `user-story.md` holds none.

### AC Status Summary

- Source: `.dev/active/0069-target-walmart-sync-receipts/spec.md`, `.dev/active/0069-target-walmart-sync-receipts/user-story.md`
- Total AC items: 149
- Checked off (delivered): 149
- Remaining (unchecked): 0
- Items remaining: none

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0069-target-walmart-sync-receipts/spec.md` | 105 | 105 | 0 | Checkbox-backed; confirmed at `3530b2d` |
| `.dev/active/0069-target-walmart-sync-receipts/user-story.md` | 44 | 44 | 0 | Checkbox-backed; confirmed at `3530b2d` |
