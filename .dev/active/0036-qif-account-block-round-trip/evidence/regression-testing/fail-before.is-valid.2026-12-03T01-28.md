# Fail-Before: `QTransaction.is_valid` (Issue #36, [P2-T1] to [P2-T3])

Timestamp: 2026-12-03T01-28
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/data_model/q_wrapper/test_qif_transaction_regressions.py --cov=quicken_helper.data_model.q_wrapper.q_transaction --cov-branch --cov-report=term-missing
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: [P2-T1] run: 1 failed, 10 passed. The new test fails with ValueError raised by `to_dict` (AC-10 fail-before). Later runs for [P2-T2] and [P2-T3] are appended below.

## [P2-T1] run (2026-12-03T01-28)

- Failing node ID: `tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_to_dict_accepts_uncategorized_zero_amount` — `ValueError: Invalid Transaction. Must have values for at least date, category, and amount to return a dictionary` (raised by `QTransaction.to_dict`).
- All 10 other tests in the file pass.

## [P2-T2] run (2026-12-03T01-29)

Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/data_model/q_wrapper/test_qif_transaction_ordering.py -rA --cov=quicken_helper.data_model.q_wrapper.q_transaction --cov-branch --cov-report=term-missing
EXIT_CODE: 1 (expected 1); 3 failed, 16 passed.

- `tests/data_model/q_wrapper/test_qif_transaction_ordering.py::test_is_valid_reports_required_fields[overrides2-True]` (`{"amount": Decimal(0)}`) — `AssertionError` (`assert False is True`).
- `tests/data_model/q_wrapper/test_qif_transaction_ordering.py::test_is_valid_reports_required_fields[overrides3-True]` (`{"category": ""}`) — `AssertionError` (`assert False is True`).
- `tests/data_model/q_wrapper/test_qif_transaction_ordering.py::test_to_dict_rejects_invalid_transaction` — `AssertionError: Regex pattern did not match.` (pattern `Must have a date`; the raised message is the pre-fix text).
- Passing: `test_is_valid_reports_required_fields[overrides1-False]` (sentinel date) and `[overrides0-True]`; all other tests in the file.

## [P2-T3] run (2026-12-03T01-30)

Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/data_model/q_wrapper/test_qif_transaction_regressions.py -rA --cov=quicken_helper.data_model.q_wrapper.q_transaction --cov-branch --cov-report=term-missing
EXIT_CODE: 1 (expected 1); 3 failed, 8 passed.

- `tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_is_valid_accepts_blank_category_with_splits[blank-category-without-splits]` — `AssertionError` (`assert False is True`).
- `tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_is_valid_accepts_blank_category_with_splits[zero-amount]` — `AssertionError` (`assert False is True`).
- `tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_to_dict_accepts_uncategorized_zero_amount` — `ValueError` (the [P2-T1] test, still before its fix).
- Passing: `[blank-category-with-split]` and `[missing-date]`, and every other test in the file.
