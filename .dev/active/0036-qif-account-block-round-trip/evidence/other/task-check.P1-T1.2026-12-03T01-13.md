# Task Check [P1-T1]

Timestamp: 2026-12-03T01-13
Command: sh SCRATCH/issue-36-taskcheck.sh quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter "<changed test file>" <selection>
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black, Ruff, and Pyright exit 0 on the changed file; the selection runs 12 tests with 1 expected failure (`[expect-fail]`) and 11 passing.

- Changed files: `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py`.
- Selection rule: no production file changed; the selection is the test file the task edits.
- Selection: `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py`.

| Step | Command | Exit code | Result |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check <file>` | 0 | 1 file would be left unchanged |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix <file>` | 0 | All checks passed! |
| Type check | `env -u VIRTUAL_ENV poetry run pyright <file>` | 0 | 0 errors |
| Tests | launcher pytest over the selection | 1 | 11 passed, 1 failed (expected: `test_investment_security_survives_emit_and_reparse`, AssertionError) |
