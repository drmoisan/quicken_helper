# Feature Audit: Amazon Export Adapter (#65)

---

**Audit Date:** 2026-12-05
**Feature Folder:** `.dev/active/0065-amazon-export-adapter`
**Base Branch:** `origin/epic/all-in-one-helper-integration`
**Head Branch:** `feature/amazon-export-adapter-65-exec-r2`
**Work Mode:** `full-feature`
**Audit Type:** Acceptance review of the first reviewed head (epic #62 child 4, fast mode, `child_ci: integration_only`)

---

## Scope and Baseline

- **Base branch:** `origin/epic/all-in-one-helper-integration` at `31e0ea028d6401993e8132d82cf971756691e0bc`
- **Head branch/commit:** `feature/amazon-export-adapter-65-exec-r2` (commit `cc75526a4f47fe90d3acfbfffe20df8b66bbffac`; no pull request and no workflow run)
- **Merge base:** `31e0ea028d6401993e8132d82cf971756691e0bc` (the integration tip, which already contains sibling #66)
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-05 14:59:46 UTC for head `cc75526`; current) and `git diff 31e0ea0..cc75526` (86 files)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `evidence/baseline/*`; `evidence/other/upstream-contract-check.2026-12-05T09-36.md` and the task-check files; `evidence/qa-gates/phase-gate.P1..P3`, `final-python-static.2026-12-05T14-53.md`, `final-pytest.2026-12-05T14-53.md`, `final-ts-static.2026-12-05T14-54.md`, `final-jest.2026-12-05T14-54.md`, `privacy-scan.2026-12-05T14-57.md`, `coverage-compare.2026-12-05T14-57.md`, `self-review.2026-12-05T14-57.md`
  - Additional evidence: reviewer re-read of both coverage files with a freshness check against the head; reviewer privacy range scan to `cc75526` (all rules 0); reviewer `grep` location of the named acceptance tests; direct reading of `adapter.py`, `source.py`, `mapper.py`, `handlers_orders_amazon.py`, the panel files, and the shared-file diffs; reviewer inspection of `desktop/renderer/orders/OrdersView.tsx`
- **Feature folder used:** `.dev/active/0065-amazon-export-adapter`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (AC1 to AC15, numbered in source order, as the plan numbers them) and `user-story.md` `## Acceptance Criteria` (U1 to U11)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The `issue.md` early-draft criteria are not an AC source in this mode.
- **Scope note:** AC15 includes CI results (`Privacy scan` job and the CI toolchains) that no workflow run has produced for this child; it is pending integration CI and non-blocking under `child_ci: integration_only`. Owner directive OD-24 (spec PD-11) makes per-order transactions the intended behavior; missing atomicity is not evaluated as a gap. The reviewer did not re-run the test suites or static checks; results are read from the final-QC artifacts, which the coverage-file freshness check ties to the reviewed head.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0065-amazon-export-adapter/spec.md` — AC1 to AC15
- `.dev/active/0065-amazon-export-adapter/user-story.md` — U1 to U11

### From spec.md

1. AC1: adapter implements `OrderSourceAdapter`; ZIP, one nested ZIP level within bounds, and folder through `ExportSource`; in-memory fixtures.
2. AC2: classification by header signature; `ExportHeaderError` with all differences in one message; extras alone reported in `unrecognized_columns`.
3. AC3: exact `Decimal` parsing with property test; PD-15 amount mapping; `ExportOrderError` naming file, row, and check.
4. AC4: non-USD orders skipped and counted; nothing stored.
5. AC5: per-shipment charges; two shipments give two charges; unshipped rows flagged.
6. AC6: return marking, refund linking, `refund_unlinked`, orphan counting.
7. AC7: start-date boundary through the import service; cancelled rows excluded and counted.
8. AC8: idempotent re-import against in-memory SQLite.
9. AC9: typed errors from `adapter.read`; no cell value in errors or logs; partial-import failure and cancellation surface unchanged; re-run repairs.
10. AC10: sidecar method behavior and error mapping, verified with a fake service.
11. AC11: Python contract files and tests; handshake and `D3_METHODS`; protocol `1.0`; no other contract change.
12. AC12: TypeScript contract tests and derived allowlist.
13. AC13: panel in its own files; one registry entry; ZIP through `openFile`; fake-bridge tests for progress, cancel, summary, and error.
14. AC14: per-file coverage and fixture rules.
15. AC15: Python and TypeScript toolchains and the `Privacy scan` job (pending integration CI).

### From user-story.md

1. U1: choose a ZIP in the panel; nested ZIP and folder work through the sidecar method.
2. U2: each order shows its items with description, quantity, unit price, line total, and item tax, exact to the cent.
3. U3: one charge per shipment; unshipped items flagged.
4. U4: non-USD orders not imported or converted; count reported.
5. U5: returns marked and linked; unlinkable refunds flagged.
6. U6: orders before the start date skipped; cancelled lines excluded.
7. U7: re-import creates no duplicates.
8. U8: damaged export or unreadable value stops with file, column, and row, no content, and nothing saved.
9. U9: progress and cancel; a cancelled import may leave saved orders; re-import completes it.
10. U10: line total is quantity times unit price before tax; unreconciled order flagged; inconsistent order stops with file and row.
11. U11: ignored files and unrecognized columns listed; no address or payment detail in result, messages, or logs.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| AC1 | Adapter; ZIP, nested ZIP, folder | PASS | `test_adapter.py::test_adapter_retailer_is_amazon`; `test_source.py` flat, nested, folder (fake listing), bound and nesting failures; `source.py` reviewed | `final-pytest.2026-12-05T14-53.md` (3173 passed) | |
| AC2 | Header classification and errors | PASS | `test_columns.py`, `test_errors.py::test_amazon_export_error_is_order_source_error`; `_classify` validates every order-history header before parsing rows | same | |
| AC3 | Decimal parsing and amount mapping | PASS | `test_parsing.py::test_parse_amount_round_trips_plain_and_grouped` (`hypothesis`), `test_parse_quantity_rejects_zero_negative_and_fraction`; `test_mapper.py::test_line_total_is_quantity_times_unit_price_not_total_owed`, `test_negative_unit_price_raises_export_order_error`; `mapper.py` `_draft_order` and `build_order` reviewed | same | |
| AC4 | Non-USD skipped and counted | PASS | `test_mapper.py::test_non_usd_order_skipped_and_counted`; `map_order_history` skips the group before parsing amounts | same | |
| AC5 | Per-shipment charges | PASS | `test_charges.py` (two shipments, shared key, unshipped), `test_zero_sum_shipment_yields_no_charge`, `test_charge_date_is_earliest_ship_date_of_group` | same | |
| AC6 | Returns and refunds | PASS | `test_returns.py` including `test_unlinked_refund_is_not_stored_and_flags_order`, `test_refund_above_item_bound_raises_export_order_error`, orphan row test | same | |
| AC7 | Start date and cancelled rows | PASS | `test_adapter.py::test_start_date_boundary_through_import_service` (day before, on, after, through the real service); cancelled-row test in `test_mapper.py` | same | |
| AC8 | Idempotent re-import | PASS | `test_adapter.py::test_reimport_is_idempotent` (same rows, every outcome `UNCHANGED`) | same | |
| AC9 | Typed errors; no cell value; partial import and repair | PASS | `test_late_bad_row_raises_export_value_error_before_any_upsert`, `test_export_without_order_history_csv_raises_layout_error_before_import`, `test_planted_sentinel_appears_in_no_error_or_log_record`, `test_failed_upsert_keeps_earlier_orders_and_rerun_repairs`, `test_cancel_after_first_order_keeps_it_and_rerun_repairs`; `test_source.py::test_export_without_csv_entries_raises_export_layout_error` | same | Per-order transactions are the intended behavior (OD-24); no atomicity emulation found |
| AC10 | Sidecar method | PASS | `tests/sidecar/test_sidecar_handlers_orders_amazon.py` including `test_handler_surfaces_partial_import_failure_unchanged`, `test_default_import_amazon_export_passes_settings_start_date`; `handlers_orders_amazon.py` reviewed | same | A missing folder path maps to -32004 instead of -32003 (code review, Minor); the criterion's `OSError` mapping is verified with the fake |
| AC11 | Python contract files | PASS | schema `orders.amazon.import.schema.json` and three examples; `system.handshake.response.json` and `D3_METHODS` list the method; `test_contract_completeness`, `test_dispatcher_messages_validate`, `test_every_example_validates`; no other contract file in the diff | `final-pytest`; `git diff --name-only 31e0ea0 HEAD -- contracts` | |
| AC12 | TypeScript contract and allowlist | PASS | `v1-methods.ts` `MethodMap` and `methodNameRecord` entries; `protocol-v1.contract.test.ts` fixture; `channels.test.ts` allowlist length; tsc 0 errors | `final-jest.2026-12-05T14-54.md` (768 passed); `final-ts-static` | |
| AC13 | Panel | PASS | three files under `desktop/renderer/orders/amazon/`; one `ORDER_SOURCES` entry; `AmazonImportPanel.test.tsx` tests for ZIP selection with the filter, progress, cancel, result summary, and the precise error | `final-jest` | |
| AC14 | Per-file coverage and fixture rules | PASS | reviewer re-read: 13 Python and 6 TypeScript changed production files at 100% line, branch at least 95.45%; in-memory fixtures only | `coverage-compare.2026-12-05T14-57.md`; reviewer scratch script | |
| AC15 | Toolchains and `Privacy scan` job | UNVERIFIED | Local part verified: static and test artifacts all exit 0; reviewer privacy range scan to `cc75526` all rules 0. The CI job `Privacy scan` (with owner patterns) and the CI toolchains have not run | `final-*` artifacts; reviewer privacy command in the policy audit | Pending integration CI; non-blocking; stays unchecked |
| U1 | ZIP in the panel; nested ZIP and folder via sidecar | PASS | AC1, AC13 | `final-pytest`, `final-jest` | |
| U2 | Items show description, quantity, unit price, line total, item tax | PARTIAL | Data side verified: `unit_price`, `line_total`, `item_tax` stored exactly (AC3) and returned by `orders.get` (`OrdersOrderItem`, `v1-methods.ts` lines 271-279). Display side not met: `desktop/renderer/orders/OrdersView.tsx` line 95 renders description, quantity, and line total only | reviewer read of `OrdersView.tsx` | Blocking; the change is in a #64-owned file outside the OD-24 scope; class `human_decision_required` (see remediation inputs) |
| U3 | One charge per shipment; unshipped flagged | PASS | AC5 | `final-pytest` | |
| U4 | Non-USD not imported; count reported | PASS | AC4; `skipped_non_usd_count` in the result and panel summary | `final-pytest`, `final-jest` | |
| U5 | Returns and refunds | PASS | AC6 | `final-pytest` | |
| U6 | Start date and cancelled lines | PASS | AC7 | `final-pytest` | |
| U7 | No duplicates on re-import | PASS | AC8 | `final-pytest` | |
| U8 | Damaged export stops with file, column, row; nothing saved | PASS | AC2, AC9; panel error test shows file, column, and row | `final-pytest`, `final-jest` | |
| U9 | Progress, cancel, re-import completes | PASS | AC9, AC13 | `final-pytest`, `final-jest` | |
| U10 | Line total rule; reconciliation flag; inconsistent order stops | PASS | AC3; `test_unreconciled_order_has_no_total_and_amount_reconciliation_flag` | `final-pytest` | |
| U11 | Ignored files and unrecognized columns; no address or payment detail | PASS | `test_import_result_counts_flags_ignored_files_and_unrecognized_columns`; sentinel test; address columns never read; payment label inspected only in `_is_gift_payment` | `final-pytest` | |

---

## Summary

**Overall Feature Readiness:** NOT READY (owner decision needed on U2)

**Criteria summary:**
- **PASS:** 24 criteria
- **PARTIAL:** 1 criterion (U2)
- **UNVERIFIED:** 1 criterion (AC15; the CI part is pending integration CI and non-blocking under `child_ci: integration_only`; the local part is verified)
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. U2: the Orders view does not show unit price and item tax. The fix is a small additive display change in `OrdersView.tsx`, a #64-owned file that OD-24 and plan P3-T2 exclude from this branch's edits, so it is classed `human_decision_required`: the owner either authorizes the edit (here or in a follow-up item) or amends the criterion.
2. AC15: the CI job `Privacy scan` with owner patterns and the CI toolchains have not run.

**Recommended follow-up verification steps:**

1. Obtain the owner decision on U2; if the edit is authorized, add the two fields to the item line of `OrdersView.tsx` with a test in `OrdersView.test.tsx`, then re-review U2.
2. On the integration branch, confirm `Privacy scan`, `quality-checks7`, `desktop / TypeScript toolchain`, `Desktop packaging smoke`, and `CI Required Gate`; then check off AC15.
3. Consider the non-blocking folder-path error mapping of the code review (`os.walk` ignores errors).

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files.
- Criteria evaluated as **PARTIAL** or **UNVERIFIED** stay unchecked with the reason recorded above.

No item is newly checked off by this review. The 24 items evaluated as PASS were already checked by the executor and are confirmed at `cc75526`. AC15 in `spec.md` and U2 in `user-story.md` are unchecked and stay unchecked. No source file was edited by this review.

The Definition of Done and Seeded Test Conditions checkboxes of `spec.md` are outside `## Acceptance Criteria` and are not evaluated as criteria.

### AC Status Summary

- Source: `.dev/active/0065-amazon-export-adapter/spec.md`, `.dev/active/0065-amazon-export-adapter/user-story.md`
- Total AC items: 26
- Checked off (delivered): 24
- Remaining (unchecked): 2
- Items remaining: AC15 "The Python toolchain (Black, Ruff, Pyright strict) and the TypeScript toolchain (format, lint, typecheck, `lint:arch`, Jest, renderer build) pass, and the `Privacy scan` over the branch is green with only synthetic content. (pending integration CI)"; U2 "After an import, each Amazon order shows its items with description, quantity, unit price, line total, and item tax, with every amount exact to the cent."

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0065-amazon-export-adapter/spec.md` | 15 | 14 | 1 | Checkbox-backed; AC15 pending integration CI |
| `.dev/active/0065-amazon-export-adapter/user-story.md` | 11 | 10 | 1 | Checkbox-backed; U2 PARTIAL, owner decision needed |
