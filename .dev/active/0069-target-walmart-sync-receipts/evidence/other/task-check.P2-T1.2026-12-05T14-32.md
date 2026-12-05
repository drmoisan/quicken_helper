# Task Check [P2-T1]

Timestamp: 2026-12-05T14-32
Command: sh SCRATCH/issue-69-pycheck.sh <changed files> -- <selection> (Black --check, Ruff check --no-fix, Pyright on the changed files; launcher `pytest` suite over the selection)
EXIT_CODE: 0
Output Summary: Black 4 files would be left unchanged (a preceding `black` run reformatted one new test file); Ruff All checks passed! (after replacing a tuple `isinstance` form flagged UP038); Pyright 0 errors (after replacing untyped lambdas in a parametrize table with named readers); pytest 30 passed, 0 failed. Informational: `strict_readers.py` and `shape_report.py` 100% line and branch.

## Changed Files

- `quicken_helper/orders/adapters/strict_readers.py` (new)
- `quicken_helper/orders/adapters/shape_report.py` (new)
- `tests/orders/adapters/test_strict_readers.py` (new)
- `tests/orders/adapters/test_shape_report.py` (new)

## Selection

Rule (`### Test Selections`): mirrored tests of the changed production files, the test files the task creates, and `tests/orders/adapters/test_adapters_source_scan.py` for a change under `quicken_helper/orders/adapters/`; a Grep of `tests/` for `strict_readers` and `shape_report` finds only the new files.

- `tests/orders/adapters/test_strict_readers.py`
- `tests/orders/adapters/test_shape_report.py`
- `tests/orders/adapters/test_adapters_source_scan.py`

## Commands and Exit Codes

| Step | Command | Exit code |
|---|---|---|
| Format fix | `poetry run black quicken_helper/orders/adapters tests/orders/adapters` | 0 (1 test file reformatted) |
| Format | `poetry run black --check <files>` | 0 |
| Lint | `poetry run ruff check --no-fix <files>` | 0 |
| Type check | `poetry run pyright <files>` | 0 |
| Tests | `run-test-suite.sh pytest <selection>` | 0 (30 passed) |

Named tests passing: `test_json_number_decodes_to_decimal_of_its_text`, `test_each_violation_raises_unknown_shape` (missing key, wrong type, NaN and Infinity amounts, non-decimal text, boolean and array amounts, unknown enumerated value, invalid calendar date, unparseable date, object for array, array for object; each asserts path, expected, and found type), `test_extra_keys_are_ignored`, `test_embedded_json_zero_or_several_blocks_raise` (zero, several, unclosed, invalid), `test_report_lists_paths_and_types_without_values`, `test_digit_key_is_rendered_as_placeholder`, `test_report_is_truncated_at_cap`; additional `test_violation_message_holds_no_value`, `test_date_time_text_gives_its_date`, `test_optional_readers_return_none_for_absent_or_null`, `test_optional_readers_return_present_values_and_reject_wrong_types`, `test_embedded_json_single_block_is_decoded`, `test_json_type_names_and_index_path`, `test_as_mapping_rejects_non_object`; `test_adapters_use_no_float`, `test_pypdf_imported_only_by_pdf_text`.
