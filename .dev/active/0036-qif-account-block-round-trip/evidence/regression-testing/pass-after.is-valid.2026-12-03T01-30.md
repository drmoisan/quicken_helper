# Pass-After: `QTransaction.is_valid` (Issue #36, [P2-T4])

Timestamp: 2026-12-03T01-30
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <S-QT selection> --cov=quicken_helper.data_model.q_wrapper.q_transaction --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Output Summary: 142 passed, 0 failed over S-QT after the model fix (`is_valid` returns `self.date != _MISSING_DATE`; `to_dict` message "Invalid Transaction. Must have a date to return a dictionary"; docstrings state the date-only rule). Every [P2-T1] to [P2-T3] test passes (AC-10). Module coverage (informational): 115/115 lines, 56/56 branches.

## Previously failing tests now passing

- `tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_to_dict_accepts_uncategorized_zero_amount`
- `tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_is_valid_accepts_blank_category_with_splits[blank-category-without-splits]`
- `tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_is_valid_accepts_blank_category_with_splits[zero-amount]`
- `tests/data_model/q_wrapper/test_qif_transaction_ordering.py::test_is_valid_reports_required_fields[overrides2-True]`
- `tests/data_model/q_wrapper/test_qif_transaction_ordering.py::test_is_valid_reports_required_fields[overrides3-True]`
- `tests/data_model/q_wrapper/test_qif_transaction_ordering.py::test_to_dict_rejects_invalid_transaction` (sentinel date; message matches `Must have a date`)

Sentinel-date rows (`[missing-date]`, `[overrides1-False]`) still report False.

## Selection (S-QT: tokens `q_transaction`, `QTransaction`; 14 files)

`tests/data_model/q_wrapper/test_qif_transaction_regressions.py`, `tests/data_model/q_wrapper/test_qif_transaction_ordering.py`, `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py`, `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py`, `tests/data_model/excel/test_excel_transaction.py`, `tests/controllers/test_match_excel_workflows.py`, `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py`, `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py`, `tests/controllers/test_io_service_errors.py`, `tests/data_model/q_wrapper/test_qif_transaction.py`, `tests/controllers/test_match_session_internals.py`, `tests/utilities/test_data_conversion.py`, `tests/gui_viewers/test_merge_tab.py` (run, not edited), `tests/controllers/test_match_excel.py`.

A Grep of the repository for `Must have values`, `Invalid Transaction`, and `is_valid(` found no other test asserting the old message or rule.
