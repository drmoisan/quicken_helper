# Task Check — P1-T3

Timestamp: 2026-12-05T13-42
Command: env -u VIRTUAL_ENV poetry run black --check quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV poetry run pyright quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/orders/adapters/amazon/test_parsing.py
EXIT_CODE: 0
Output Summary: Black 8 files unchanged (after one formatting rewrite of test_parsing.py and a restart); Ruff all checks passed (after one import-order fix in test_parsing.py); Pyright 0 errors (after typing the `next` default as `list[str]`); pytest selection 47 passed, 0 failed, including `test_parse_amount_round_trips_plain_and_grouped`, `test_parse_quantity_rejects_zero_negative_and_fraction`, and `test_read_rows_checks_cancellation_every_batch`.

## Changed files

- `quicken_helper/orders/adapters/amazon/parsing.py` (new)
- `tests/orders/adapters/amazon/test_parsing.py` (new)

## Selection

- Rule: mirrored test file of the changed production file, plus test files that import it. No other test imports `parsing`.
- Selection: `tests/orders/adapters/amazon/test_parsing.py`.

## Commands

| Step | Command | Exit code |
|---|---|---|
| Format | `poetry run black --check` on the changed paths | 0 |
| Lint | `poetry run ruff check --no-fix` on the changed paths | 0 |
| Type check | `poetry run pyright` on the changed paths | 0 |
| Tests | launcher `pytest` suite with the selected file | 0 (47 passed) |
