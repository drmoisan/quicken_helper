# Task Check [P1-T6]

Timestamp: 2026-12-05T14-23
Command: sh SCRATCH/issue-69-pycheck.sh <changed files> -- <selection> (Black --check, Ruff check --no-fix, Pyright on the changed files; launcher `pytest` suite over the selection)
EXIT_CODE: 0
Output Summary: Black 5 files would be left unchanged (a preceding `black` run reformatted two new test files); Ruff All checks passed!; Pyright 0 errors; pytest 21 passed, 0 failed.

## Changed Files

- `quicken_helper/orders/adapters/not_imported.py` (new)
- `quicken_helper/orders/adapters/receipts/adapter.py` (new)
- `tests/orders/adapters/test_not_imported.py` (new)
- `tests/orders/adapters/receipts/test_receipt_adapter.py` (new)
- `tests/orders/adapters/test_adapters_source_scan.py` (new)

## Selection

Rule (`### Test Selections`): mirrored tests of the changed production files, the test files the task creates, and `tests/orders/adapters/test_adapters_source_scan.py` (created by this task) for the change under `quicken_helper/orders/adapters/`; a Grep of `tests/` for `adapters.not_imported` and `receipts.adapter` finds only the new files.

- `tests/orders/adapters/test_not_imported.py`
- `tests/orders/adapters/receipts/test_receipt_adapter.py`
- `tests/orders/adapters/test_adapters_source_scan.py`

## Commands and Exit Codes

| Step | Command | Exit code |
|---|---|---|
| Format fix | `poetry run black quicken_helper/orders/adapters tests/orders/adapters` | 0 (2 test files reformatted) |
| Format | `poetry run black --check <files>` | 0 |
| Lint | `poetry run ruff check --no-fix <files>` | 0 |
| Type check | `poetry run pyright <files>` | 0 |
| Tests | `run-test-suite.sh pytest <selection>` | 0 (21 passed) |

Named tests passing: `test_valid_fields_build_order`, `test_failed_check_becomes_entry_with_stated_amounts` (`items_subtotal`, `order_total`, `positivity`), `test_entry_json_uses_decimal_strings_and_null`, `test_story_receipt_maps_to_reconciled_order`, `test_legitimate_receipts_map_to_reconciled_orders` (deposit inside, bag fee, tip, discount keyword, negative discount), `test_flagged_receipt_is_reported_not_built`, `test_merchant_or_date_missing_is_reported_not_built`, `test_zero_total_receipt_reports_positivity`, `test_order_identifier_is_stable_and_content_derived`, `test_adapter_satisfies_order_source_adapter_protocol`, `test_adapters_use_no_float`, `test_pypdf_imported_only_by_pdf_text`; additional `test_deposit_inside_item_names_its_linked_line`, `test_unflagged_result_without_merchant_is_rejected`.
