# Task Check [P2-T2]

Timestamp: 2026-12-03T01-29
Command: sh SCRATCH/issue-36-taskcheck.sh quicken_helper.data_model.q_wrapper.q_transaction "<changed test file>" <selection> -rA
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black, Ruff, Pyright exit 0; 16 passed, 3 expected failures (`[expect-fail]`, all AssertionError): the two updated `is_valid` rows and the `to_dict` message match.

- Changed files: `tests/data_model/q_wrapper/test_qif_transaction_ordering.py` (intentional update: two `is_valid` rows expect True; `to_dict` invalid case uses the sentinel date and matches `Must have a date`; docstrings updated).
- Selection rule: no production file changed; the selection is the test file the task edits.

| Step | Command | Exit code | Result |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check <file>` | 0 | 1 file would be left unchanged |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix <file>` | 0 | All checks passed! |
| Type check | `env -u VIRTUAL_ENV poetry run pyright <file>` | 0 | 0 errors |
| Tests | launcher pytest over the selection | 1 | 16 passed, 3 failed (expected) |
