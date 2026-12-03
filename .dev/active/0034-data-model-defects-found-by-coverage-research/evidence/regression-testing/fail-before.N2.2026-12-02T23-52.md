# Fail-Before: N2 ([P1-T5])

Timestamp: 2026-12-02T23-52
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/data_model/q_wrapper/test_qif_transaction_regressions.py -rA --cov=quicken_helper.data_model.q_wrapper.q_transaction --cov-branch --cov-report=term-missing
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 1 failed, 9 passed on the tree before the N2 fix. The positive case fails with AssertionError (`is_valid()` returned False for a dated, non-zero transaction with `category=""` and one `QSplit`); the three negative cases pass, as the plan expects (AC-14 fail-before).

## Failing tests

| Node ID | Exception | Observed |
|---|---|---|
| tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_is_valid_accepts_blank_category_with_splits[blank-category-with-split] | AssertionError | `assert False is True` |

## Passing negative cases

- test_is_valid_accepts_blank_category_with_splits[blank-category-without-splits]
- test_is_valid_accepts_blank_category_with_splits[missing-date]
- test_is_valid_accepts_blank_category_with_splits[zero-amount]
