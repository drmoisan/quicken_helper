# Task Check [P3-T5] ([expect-fail])

Timestamp: 2026-12-03T00-08
Command: sh SCRATCH/issue-34-taskcheck.sh (Black check, Ruff --no-fix, Pyright on the changed file; launcher pytest of the selection with --cov=quicken_helper.utilities.core_util --cov-branch --cov-report=term-missing)
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black 0, Ruff 0 (All checks passed!), Pyright 0 (0 errors); pytest 2 failed, 23 passed. The only failures are the two named [P3-T5] tests (AttributeError and AssertionError); every other selected test passed.

- Changed files: tests/utilities/test_core_util_convert_value.py.
- Selection rule: test files the task edits (no production file changed).
- Selection: tests/utilities/test_core_util_convert_value.py.
