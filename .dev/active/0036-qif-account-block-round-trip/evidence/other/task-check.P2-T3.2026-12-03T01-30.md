# Task Check [P2-T3]

Timestamp: 2026-12-03T01-30
Command: sh SCRATCH/issue-36-taskcheck.sh quicken_helper.data_model.q_wrapper.q_transaction "<changed test file>" <selection> -rA
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black, Ruff, Pyright exit 0; 8 passed, 3 expected failures: the two updated rows (AssertionError) and the [P2-T1] test (ValueError), all within their `[expect-fail]` windows.

- Changed files: `tests/data_model/q_wrapper/test_qif_transaction_regressions.py` (intentional update: rows `blank-category-without-splits` and `zero-amount` expect True; docstring states the date-only rule).
- Selection rule: no production file changed; the selection is the test file the task edits.

| Step | Command | Exit code | Result |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check <file>` | 0 | 1 file would be left unchanged |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix <file>` | 0 | All checks passed! |
| Type check | `env -u VIRTUAL_ENV poetry run pyright <file>` | 0 | 0 errors |
| Tests | launcher pytest over the selection | 1 | 8 passed, 3 failed (expected) |
