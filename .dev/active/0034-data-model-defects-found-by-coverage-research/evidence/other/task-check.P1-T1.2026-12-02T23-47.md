# Task Check [P1-T1] ([expect-fail])

Timestamp: 2026-12-02T23-47
Command: sh SCRATCH/issue-34-taskcheck.sh (Black check, Ruff --no-fix, Pyright on the changed files; launcher pytest of the selection with --cov=quicken_helper.data_model.q_wrapper.q_transaction --cov=quicken_helper.controllers.match_excel --cov-branch --cov-report=term-missing)
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black 0 (2 files unchanged), Ruff 0 (All checks passed!), Pyright 0 (0 errors); pytest 3 failed, 12 passed. The only failures are the three named [P1-T1] tests, each AssertionError; every other selected test passed.

- Changed files: tests/data_model/q_wrapper/test_qif_transaction_regressions.py (new), tests/controllers/test_match_excel_workflows.py.
- Selection rule: test files the task creates or edits (no production file changed).
- Selection: tests/data_model/q_wrapper/test_qif_transaction_regressions.py, tests/controllers/test_match_excel_workflows.py.
- Basename check: Glob `tests/**/test_qif_transaction_regressions.py` returned no match before creation.
