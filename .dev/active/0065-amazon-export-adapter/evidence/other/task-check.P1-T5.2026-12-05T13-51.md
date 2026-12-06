# Task Check — P1-T5

Timestamp: 2026-12-05T13-51
Command: env -u VIRTUAL_ENV poetry run black --check quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV poetry run pyright quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/orders/adapters/amazon/test_mapper.py tests/orders/adapters/amazon/test_source.py
EXIT_CODE: 0
Output Summary: Black 13 files unchanged (after one formatting rewrite of mapper.py and a restart); Ruff all checks passed; Pyright 0 errors; pytest selection 45 passed, 0 failed, including every named P1-T5 test (`test_line_total_is_quantity_times_unit_price_not_total_owed`, `test_item_tax_is_quantity_times_unit_price_tax`, `test_reconciled_order_total_is_sum_of_total_owed`, `test_unreconciled_order_has_no_total_and_amount_reconciliation_flag`, `test_sentinel_unit_price_leaves_line_total_and_subtotal_none`, `test_sub_cent_product_leaves_line_total_none`, `test_discounts_use_absolute_total_discounts`, `test_negative_unit_price_raises_export_order_error`, `test_cancelled_rows_are_excluded_and_counted`, `test_non_usd_order_skipped_and_counted`, `test_order_date_is_earliest_row_date`, `test_rows_grouped_by_order_id_across_files`, `test_sentinel_product_name_raises_export_value_error`, `test_sentinel_shipping_charge_counts_as_zero`, `test_gift_payment_adds_partial_gift_payment_flag`, `test_no_mapped_object_holds_a_payment_or_address_value`). The run was taken with `--cov=quicken_helper.orders.adapters.amazon.mapper --cov-branch --cov-report=term-missing` as a debugging view: `mapper.py` 100% line and branch (not gate evidence).

## Changed files

- `quicken_helper/orders/adapters/amazon/mapper.py` (new)
- `quicken_helper/orders/adapters/amazon/columns.py` (intent comments added above two comprehensions; no behavior change)
- `tests/orders/adapters/amazon/export_builders.py` (helpers `history_file` and `table_of` added)
- `tests/orders/adapters/amazon/test_mapper.py` (new)

## Selection

- Rule: mirrored test file of each changed production file, plus test files that import a changed module or helper: `test_mapper.py` (mapper), `test_columns.py` (columns; comment-only change, covered at the phase gate), and `test_source.py` (imports `export_builders`).
- Selection: `tests/orders/adapters/amazon/test_mapper.py`, `tests/orders/adapters/amazon/test_source.py`. The comment-only change of `columns.py` alters no executable line; its mirrored test runs in the phase-gate union.

## Commands

| Step | Command | Exit code |
|---|---|---|
| Format | `poetry run black --check` on the changed paths | 0 |
| Lint | `poetry run ruff check --no-fix` on the changed paths | 0 |
| Type check | `poetry run pyright` on the changed paths | 0 |
| Tests | launcher `pytest` suite with the selected files | 0 (45 passed) |
