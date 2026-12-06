# Task Check [P2-T3]

Timestamp: 2026-12-05T14-40
Command: sh SCRATCH/issue-69-pycheck.sh <changed files> -- <selection> (Black --check, Ruff check --no-fix, Pyright on the changed files; launcher `pytest` suite over the selection)
EXIT_CODE: 0
Output Summary: Black 6 files would be left unchanged (a preceding `black` run reformatted two new files; `ruff check --fix` changed nothing); Ruff All checks passed!; Pyright 0 errors; pytest 27 passed, 0 failed. Informational: `capture_orders.py` and every `walmart/` module 100% line and branch.

## Changed Files

- `quicken_helper/orders/adapters/walmart/__init__.py` (new)
- `quicken_helper/orders/adapters/walmart/keys.py` (new; the document rule is an `html` capture read through `extract_embedded_json` with the fixed marker `DOCUMENT_MARKER`; the navigation rule is a `json` capture)
- `quicken_helper/orders/adapters/walmart/parser.py` (new)
- `quicken_helper/orders/adapters/walmart/adapter.py` (new)
- `tests/orders/adapters/walmart/test_walmart_parser.py` (new)
- `tests/orders/adapters/walmart/test_walmart_adapter.py` (new)

## Selection

Rule (`### Test Selections`): mirrored tests of the changed production files, the test files the task creates, and `tests/orders/adapters/test_adapters_source_scan.py` for a change under `quicken_helper/orders/adapters/`. The Walmart modules use the shared `capture_orders.py` of [P2-T2], so the Target tests that exercise it are kept in the selection.

- `tests/orders/adapters/walmart/test_walmart_parser.py`
- `tests/orders/adapters/walmart/test_walmart_adapter.py`
- `tests/orders/adapters/target/test_target_parser.py`
- `tests/orders/adapters/target/test_target_adapter.py`
- `tests/orders/adapters/test_adapters_source_scan.py`

## Commands and Exit Codes

| Step | Command | Exit code |
|---|---|---|
| Format fix | `poetry run black quicken_helper/orders/adapters tests/orders/adapters` | 0 (2 files reformatted) |
| Lint fix | `poetry run ruff check --fix quicken_helper/orders/adapters/walmart tests/orders/adapters/walmart` | 0 (no change) |
| Format | `poetry run black --check <files>` | 0 |
| Lint | `poetry run ruff check --no-fix <files>` | 0 |
| Type check | `poetry run pyright <files>` | 0 |
| Tests | `run-test-suite.sh pytest <selection>` | 0 (27 passed) |

Named tests passing: `test_json_capture_maps_to_orders_with_decimal_amounts`, `test_html_capture_maps_embedded_block`, `test_html_capture_with_zero_or_several_blocks_raises` (zero, several), `test_no_order_returned_without_required_key` (hypothesis), `test_mismatch_is_reported_not_built` (`items_subtotal`, `order_total`), `test_tip_bag_fee_and_deposit_map_into_fees_and_reconcile` (fees `4.30`, discounts `1.50`, no unverified check), `test_adapter_satisfies_order_source_adapter_protocol`, `test_unknown_rule_raises`, `test_adapter_exposes_not_imported_entries`; the [P2-T2] Target tests; `test_adapters_use_no_float`, `test_pypdf_imported_only_by_pdf_text`.
