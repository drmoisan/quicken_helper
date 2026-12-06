# Task Check — P1-T2

Timestamp: 2026-12-05T13-39
Command: env -u VIRTUAL_ENV poetry run black --check quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV poetry run pyright quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/orders/adapters/amazon/test_errors.py tests/orders/adapters/amazon/test_columns.py
EXIT_CODE: 0
Output Summary: Black 6 files unchanged (after one formatting rewrite of test_columns.py and a restart); Ruff all checks passed; Pyright 0 errors (after one fix: `_canonical_names` parameter typed `Iterable[str]`); pytest selection 28 passed, 0 failed.

## Changed files

- `quicken_helper/orders/adapters/__init__.py` (new)
- `quicken_helper/orders/adapters/amazon/__init__.py` (new)
- `quicken_helper/orders/adapters/amazon/errors.py` (new)
- `quicken_helper/orders/adapters/amazon/columns.py` (new)
- `tests/orders/adapters/amazon/test_errors.py` (new)
- `tests/orders/adapters/amazon/test_columns.py` (new)

## Selection

- Rule: mirrored test files of each changed production file under `tests/`, plus test files that import a changed module. No existing test imports the new package.
- Selection: `tests/orders/adapters/amazon/test_errors.py`, `tests/orders/adapters/amazon/test_columns.py`.

## Commands

| Step | Command | Exit code |
|---|---|---|
| Format | `poetry run black --check` on the changed paths | 0 |
| Lint | `poetry run ruff check --no-fix` on the changed paths | 0 |
| Type check | `poetry run pyright` on the changed paths | 0 |
| Tests | launcher `pytest` suite with the two selected files | 0 (28 passed) |
