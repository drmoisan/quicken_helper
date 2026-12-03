# Task Check [P1-T3] ([expect-fail])

Timestamp: 2026-12-02T23-50
Command: sh SCRATCH/issue-34-taskcheck.sh (Black check, Ruff --no-fix, Pyright on the changed file; launcher pytest of the selection with --cov=quicken_helper.data_model.q_wrapper.q_transaction --cov-branch --cov-report=term-missing)
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black 0, Ruff 0 (All checks passed!), Pyright 0 (0 errors); pytest 2 failed, 4 passed. The only failures are the CLEARED and RECONCILED cases of `test_emit_qif_writes_cleared_status_value`, each AssertionError; every other selected test passed.

- Changed files: tests/data_model/q_wrapper/test_qif_transaction_regressions.py.
- Selection rule: test files the task creates or edits (no production file changed).
- Selection: tests/data_model/q_wrapper/test_qif_transaction_regressions.py.
