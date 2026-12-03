# Task Check P1-T1

Timestamp: 2026-12-03T13-52
Command: sh SCRATCH/issue-58-taskcheck.sh PY tests/controllers/test_match_excel_transfers.py PYTEST tests/controllers/test_match_excel_transfers.py
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Black, Ruff, Pyright exit 0 on the file; the selection exits 1 with exactly the two [expect-fail] assertion failures.

- Changed files: `tests/controllers/test_match_excel_transfers.py` (new).
- Selection rule: each test file the task creates (no production file changed).
- Selection: `tests/controllers/test_match_excel_transfers.py`.
- `poetry run black --check <file>`: EXIT_CODE 0 (1 file would be left unchanged).
- `poetry run ruff check --no-fix <file>`: EXIT_CODE 0 (All checks passed!).
- `poetry run pyright <file>`: EXIT_CODE 0 (0 errors).
- launcher `pytest <selection>`: EXIT_CODE 1, 2 failed (expected; see `evidence/regression-testing/transfer-overwrite-fail-before.2026-12-03T13-52.md`).
