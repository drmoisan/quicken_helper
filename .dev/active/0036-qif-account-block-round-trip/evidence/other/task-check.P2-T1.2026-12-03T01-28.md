# Task Check [P2-T1]

Timestamp: 2026-12-03T01-28
Command: sh SCRATCH/issue-36-taskcheck.sh quicken_helper.data_model.q_wrapper.q_transaction "<changed test file>" <selection>
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black, Ruff, Pyright exit 0; 10 passed, 1 expected failure (`[expect-fail]`, ValueError from `to_dict`).

- Changed files: `tests/data_model/q_wrapper/test_qif_transaction_regressions.py` (test added).
- Selection rule: no production file changed; the selection is the test file the task edits.

| Step | Command | Exit code | Result |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check <file>` | 0 | 1 file would be left unchanged |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix <file>` | 0 | All checks passed! |
| Type check | `env -u VIRTUAL_ENV poetry run pyright <file>` | 0 | 0 errors |
| Tests | launcher pytest over the selection | 1 | 10 passed, 1 failed (expected: `test_to_dict_accepts_uncategorized_zero_amount`, ValueError) |
