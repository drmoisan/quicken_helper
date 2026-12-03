# Task Check [P1-T2]

Timestamp: 2026-12-03T01-26
Command: sh SCRATCH/issue-36-taskcheck.sh quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter "<created test file>" <selection> -rA
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black, Ruff, and Pyright exit 0 on the created file (after one Black rewrite in the first pass, which restarted the check); the selection runs 21 tests: 13 expected failures (`[expect-fail]`, all AssertionError) and 8 passing controls.

- Changed files: `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py` (created; basename unique per Glob `tests/**/test_qif_file_parser_emitter_account_blocks.py`, no prior match).
- Selection rule: no production file changed; the selection is the test file the task creates.
- First pass: Black check exit 1 (1 file would be reformatted); `poetry run black <file>` applied; the pytest stage of that pass waited through six queue timeouts (exit 75) and then reported 13 failed, 8 passed. The check restarted from step 1.

| Step | Command | Exit code | Result |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check <file>` | 0 | 1 file would be left unchanged |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix <file>` | 0 | All checks passed! |
| Type check | `env -u VIRTUAL_ENV poetry run pyright <file>` | 0 | 0 errors |
| Tests | launcher pytest over the selection | 1 | 13 failed (expected), 8 passed |
