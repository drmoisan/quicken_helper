# Task Check — P1-T4

Timestamp: 2026-12-05T13-46
Command: env -u VIRTUAL_ENV poetry run black --check quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV poetry run pyright quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/orders/adapters/amazon/test_source.py
EXIT_CODE: 0
Output Summary: Black 11 files unchanged (after one formatting rewrite of source.py and a restart); Ruff all checks passed; Pyright 0 errors; pytest selection first run 17 passed, 1 failed (`test_flat_zip_returns_csv_entries_at_any_depth` expected unsorted names; the test expectation was corrected to the documented name order), re-run 18 passed, 0 failed, including `test_export_without_csv_entries_raises_export_layout_error`. A debugging view of the same selection with coverage showed `source.py` at 100% line and branch (not gate evidence).

## Changed files

- `quicken_helper/orders/adapters/amazon/source.py` (new)
- `tests/orders/adapters/amazon/export_builders.py` (new test helper)
- `tests/orders/adapters/amazon/test_source.py` (new)

## Selection

- Rule: mirrored test file of the changed production file, plus test files that import it or the new helper. No other test imports `source` or `export_builders`.
- Selection: `tests/orders/adapters/amazon/test_source.py`.

## Commands

| Step | Command | Exit code |
|---|---|---|
| Format | `poetry run black --check` on the changed paths | 0 |
| Lint | `poetry run ruff check --no-fix` on the changed paths | 0 |
| Type check | `poetry run pyright` on the changed paths | 0 |
| Tests | launcher `pytest` suite with the selected file | 1 on the first run, 0 on the re-run (18 passed) |
