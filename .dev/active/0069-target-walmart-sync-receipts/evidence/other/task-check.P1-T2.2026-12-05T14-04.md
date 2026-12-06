# Task Check [P1-T2]

Timestamp: 2026-12-05T14-04
Command: sh SCRATCH/issue-69-pycheck.sh <changed files> -- <selection> (Black --check, Ruff check --no-fix, Pyright on the changed files; launcher `pytest` suite over the selection)
EXIT_CODE: 0
Output Summary: Black 4 files would be left unchanged (first run reformatted `quantities.py` and `reconcile.py`; rerun clean); Ruff All checks passed!; Pyright 0 errors; pytest 61 passed, 0 failed. The launcher waited for the machine test-suite lock (queue wait, not a failure).

## Changed Files

- `quicken_helper/orders/adapters/receipts/quantities.py` (new)
- `quicken_helper/orders/adapters/receipts/reconcile.py` (new)
- `tests/orders/adapters/receipts/test_receipt_quantities.py` (new)
- `tests/orders/adapters/receipts/test_receipt_reconcile.py` (new)

## Selection

Rule (`### Test Selections`): mirrored tests of the changed production files, the test files the task creates, and every test file that names a changed module (`quantities.py` imports `STANDALONE_COUNT_MARKER` from `lines.py`, unchanged; a Grep of `tests/` for `receipts.quantities` and `receipts.reconcile` finds only the new files). `test_receipt_lines.py` is included as the test of the imported constant's module.

- `tests/orders/adapters/receipts/test_receipt_quantities.py`
- `tests/orders/adapters/receipts/test_receipt_reconcile.py`
- `tests/orders/adapters/receipts/test_receipt_lines.py`

## Commands and Exit Codes

| Step | Command | Exit code |
|---|---|---|
| Format (first run) | `poetry run black --check <files>` | 1 (two files would be reformatted) |
| Format fix | `poetry run black quantities.py reconcile.py` | 0 |
| Format | `poetry run black --check <files>` | 0 |
| Lint | `poetry run ruff check --no-fix <files>` | 0 |
| Type check | `poetry run pyright <files>` | 0 |
| Tests | `run-test-suite.sh pytest <selection>` | 0 (61 passed) |

Named tests passing: `test_count_marker_forms_parse`, `test_line_identity_holds_or_fails`, `test_pack_markers_never_change_quantity`, `test_weighed_marker_is_not_a_count`, `test_single_passing_interpretation_is_accepted`, `test_total_off_by_one_cent_is_unreconciled`, `test_marker_fitting_above_and_below_is_ambiguous`, `test_equivalent_interpretations_are_accepted`, `test_missing_subtotal_and_missing_total_flags`, `test_too_many_interpretations_flag_evaluates_none`, `test_deposits_inside_or_outside_subtotal`, `test_discount_keyword_line_alternatives`, `test_several_subtotal_or_total_lines_are_each_candidates`, `test_accepted_interpretation_sums_equal_stated_values`; additional `test_unit_price_of_accepted_count_and_rejection`.
