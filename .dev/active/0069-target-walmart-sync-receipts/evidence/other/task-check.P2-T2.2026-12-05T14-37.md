# Task Check [P2-T2]

Timestamp: 2026-12-05T14-37
Command: sh SCRATCH/issue-69-pycheck.sh <changed files> -- <selection> (Black --check, Ruff check --no-fix, Pyright on the changed files; launcher `pytest` suite over the selection)
EXIT_CODE: 0
Output Summary: Black 8 files would be left unchanged (a preceding `black` run reformatted four new files); Ruff All checks passed! (after one `ruff check --fix` import-order fix in a new test file); Pyright 0 errors (after removing a redundant `cast`); pytest 16 passed, 0 failed. Informational: `capture_orders.py` 99% (its html-marker branch is exercised by [P2-T3]), `target/` modules 100%.

## Changed Files

- `quicken_helper/orders/adapters/capture_orders.py` (new; see Implementation Note)
- `quicken_helper/orders/adapters/target/__init__.py` (new)
- `quicken_helper/orders/adapters/target/keys.py` (new)
- `quicken_helper/orders/adapters/target/parser.py` (new)
- `quicken_helper/orders/adapters/target/adapter.py` (new)
- `tests/orders/adapters/target/test_target_parser.py` (new)
- `tests/orders/adapters/target/test_target_adapter.py` (new)

## Implementation Note

The P2 to P8 mapping steps that Target and Walmart share (the capture envelope `Capture`, `UnknownRuleError`, `CaptureRule`, `OrderKeys`, `parse_order`, `parse_captures`, and the `CaptureOrderAdapter` base) are placed in one module, `quicken_helper/orders/adapters/capture_orders.py`, so that [P2-T3] does not duplicate them (reusability rule of `general-code-change.md`). Each retailer's `keys.py` still holds every payload key name, fee-type key, discount key, and capture rule identifier; `parser.py` binds them to the shared parse; `adapter.py` is `TargetAdapter(captures)` over the shared base. The module lies inside the feature path `quicken_helper/orders/adapters/`; no task, test, or outcome is added.

## Selection

Rule (`### Test Selections`): mirrored tests of the changed production files, the test files the task creates, and `tests/orders/adapters/test_adapters_source_scan.py` for a change under `quicken_helper/orders/adapters/`; a Grep of `tests/` for `capture_orders` and `adapters.target` finds only the new files.

- `tests/orders/adapters/target/test_target_parser.py`
- `tests/orders/adapters/target/test_target_adapter.py`
- `tests/orders/adapters/test_adapters_source_scan.py`

## Commands and Exit Codes

| Step | Command | Exit code |
|---|---|---|
| Format fix | `poetry run black quicken_helper/orders/adapters tests/orders/adapters` | 0 (4 files reformatted) |
| Lint fix | `poetry run ruff check --fix tests/orders/adapters/target/test_target_parser.py` | 0 (1 import-order fix) |
| Format | `poetry run black --check <files>` | 0 |
| Lint | `poetry run ruff check --no-fix <files>` | 0 |
| Type check | `poetry run pyright <files>` | 0 |
| Tests | `run-test-suite.sh pytest <selection>` | 0 (16 passed) |

Named tests passing: `test_valid_capture_maps_to_orders_with_decimal_amounts`, `test_missing_required_key_raises_unknown_shape`, `test_no_order_returned_without_required_key` (hypothesis over eight required key paths and three order positions), `test_subtotal_mismatch_is_reported_not_built` (reason `items_subtotal`, empty flags, stated `9.00`/`0.50`/`0.00`/null/null/`9.50`; the other order returned), `test_total_mismatch_is_reported_not_built` (reason `order_total`), `test_tip_bag_fee_and_deposit_map_into_fees_and_reconcile` (fees `3.30`, discounts `1.00`, no unverified check), `test_absent_fee_and_discount_keys_leave_fields_unset`, `test_order_identifier_and_retailer_pass_through`, `test_adapter_satisfies_order_source_adapter_protocol`, `test_unknown_rule_raises`, `test_adapter_exposes_not_imported_entries`; additional `test_order_without_payment_list_has_no_complete_charges`, `test_capture_kind_must_match_rule_kind`, `test_read_checks_cancellation`; `test_adapters_use_no_float`, `test_pypdf_imported_only_by_pdf_text`.
