# Task Check [P1-T3]

Timestamp: 2026-12-05T14-11
Command: sh SCRATCH/issue-69-pycheck.sh <changed files> -- <selection> (Black --check, Ruff check --no-fix, Pyright on the changed files; launcher `pytest` suite over the selection)
EXIT_CODE: 0
Output Summary: Black 2 files would be left unchanged; Ruff All checks passed!; Pyright 0 errors; pytest 23 passed, 0 failed. One launcher queue timeout (exit 75, lock held by another repository's pester suite) was retried; it is a queue wait, not a failure.

## Changed Files

- `quicken_helper/orders/adapters/receipts/parser.py` (new)
- `tests/orders/adapters/receipts/test_receipt_parser.py` (new)

## Selection

Rule (`### Test Selections`): mirrored test of the changed production file and the test file the task creates; a Grep of `tests/` for `receipts.parser` finds only the new file.

- `tests/orders/adapters/receipts/test_receipt_parser.py`

## Commands and Exit Codes

| Step | Command | Exit code |
|---|---|---|
| Format | `poetry run black --check <files>` | 0 |
| Lint | `poetry run ruff check --no-fix <files>` | 0 |
| Type check | `poetry run pyright <files>` | 0 |
| Tests (attempt 1) | `run-test-suite.sh pytest <selection>` | 75 (queue timeout) |
| Tests (attempt 2) | `run-test-suite.sh pytest <selection>` | 0 (23 passed) |

Named tests passing: `test_story_receipt_is_parsed`, `test_changed_subtotal_is_unreconciled_with_quantity_one`, `test_accepted_count_unit_price_times_n_equals_line_total`, `test_failed_identity_keeps_quantity_one` (includes two weighed-line cases), `test_flagged_receipt_returns_every_line_and_quantity_one`, `test_deposit_is_separate_and_linked`, `test_deposit_without_preceding_item_has_empty_link`, `test_tax_fee_tip_deposit_and_discount_sums`, `test_merchant_param_header_and_missing`, `test_purchase_date_param_patterns_invalid_and_missing`, `test_flags_are_reported_together`.
