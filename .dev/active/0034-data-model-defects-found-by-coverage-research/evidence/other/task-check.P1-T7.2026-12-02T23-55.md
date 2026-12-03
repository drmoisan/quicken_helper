# Task Check [P1-T7] ([expect-fail])

Timestamp: 2026-12-02T23-55
Command: sh SCRATCH/issue-34-taskcheck.sh (Black check, Ruff --no-fix, Pyright on the changed files; launcher pytest of the selection with --cov=quicken_helper.data_model.q_wrapper.q_transaction --cov=quicken_helper.data_model.q_wrapper.q_account --cov-branch --cov-report=term-missing)
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black 0 (2 files unchanged, after one Black rewrite of the new file and a restart), Ruff 0 (All checks passed!), Pyright 0 (0 errors); pytest 8 failed, 25 passed. The only failures are the eight named [P1-T7] tests and cases, each NotImplementedError or AssertionError as listed in fail-before.F2; every other selected test passed.

- Changed files: tests/data_model/q_wrapper/test_qif_transaction_to_dict.py (new), tests/data_model/q_wrapper/test_qif_value_object_ordering.py (`test_qaccount_to_dict_raises_not_implemented` replaced by `test_qaccount_to_dict_serializes_fields`; module docstring updated).
- Selection rule: test files the task creates or edits (no production file changed).
- Selection: tests/data_model/q_wrapper/test_qif_transaction_to_dict.py, tests/data_model/q_wrapper/test_qif_value_object_ordering.py.
- Basename check: Glob `tests/**/test_qif_transaction_to_dict.py` returned no match before creation.
- Restart: the first run reported Black exit 1 (one file would be reformatted); Black was applied and the check restarted.
