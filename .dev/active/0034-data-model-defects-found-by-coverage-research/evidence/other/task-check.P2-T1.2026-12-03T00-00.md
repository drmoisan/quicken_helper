# Task Check [P2-T1] ([expect-fail])

Timestamp: 2026-12-03T00-00
Command: sh SCRATCH/issue-34-taskcheck.sh (Black check, Ruff --no-fix, Pyright on the changed file; launcher pytest of the selection with --cov=quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter --cov-branch --cov-report=term-missing)
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black 0, Ruff 0 (All checks passed!), Pyright 0 (0 errors); pytest 3 failed, 9 passed. The only failures are the three named [P2-T1] tests (two AssertionError, one DID NOT RAISE); every other selected test passed.

- Changed files: tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py.
- Selection rule: test files the task edits (no production file changed).
- Selection: tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py.
