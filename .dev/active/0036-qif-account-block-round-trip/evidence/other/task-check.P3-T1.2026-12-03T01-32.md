# Task Check [P3-T1]

Timestamp: 2026-12-03T01-32
Command: sh SCRATCH/issue-36-taskcheck.sh quicken_helper.legacy.qif_writer "<created test file>" <selection> -rA
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black, Ruff, Pyright exit 0 on the created file; 8 expected failures (`[expect-fail]`, all AssertionError) and 2 passing controls.

- Changed files: `tests/legacy/test_qif_writer_dates_tags.py` (created; basename unique per Glob `tests/**/test_qif_writer_dates_tags.py`, no prior match).
- Selection rule: no production file changed; the selection is the test file the task creates.

| Step | Command | Exit code | Result |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check <file>` | 0 | 1 file would be left unchanged |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix <file>` | 0 | All checks passed! |
| Type check | `env -u VIRTUAL_ENV poetry run pyright <file>` | 0 | 0 errors |
| Tests | launcher pytest over the selection | 1 | 8 failed (expected), 2 passed |
