# Defect Note P2-T1

Timestamp: 2026-12-02T22-03
Command: none (review of the test design against the spec `## Known Defects (Follow-ups)`)
EXIT_CODE: 0
Output Summary: Tests for `excel_transaction.py` avoid the path of F5; no test asserts a defective result.

- Test file: `tests/data_model/excel/test_excel_transaction.py`.
- F5 (`extract_string_field_from_rows` joins a `set`, so the order of more than one distinct value depends on the string hash seed): skipped path is any call with more than one distinct non-empty value. `test_extract_string_field_from_rows_single_distinct_value` and `test_build_transaction_with_splits_maps_memo_and_rationale` use one distinct payee value only.
- F9 (research, not in the spec list; dataclass-generated `ExcelTransaction.__eq__`): no test asserts equality of `ExcelTransaction` objects; only `__hash__` is asserted.
