# Task Check — P1-T7

Timestamp: 2026-12-05T13-55
Command: env -u VIRTUAL_ENV poetry run black --check quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV poetry run pyright quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/orders/adapters/amazon/test_returns.py
EXIT_CODE: 0
Output Summary: Black 17 files unchanged (after formatting rewrites of returns.py and test_returns.py and a restart); Ruff all checks passed; Pyright 0 errors; pytest selection 16 passed, 0 failed, including `test_unlinked_refund_is_not_stored_and_flags_order`, `test_orphan_rows_are_counted_without_error`, and `test_refund_above_item_bound_raises_export_order_error`. Debugging view with `--cov=quicken_helper.orders.adapters.amazon.returns --cov-branch --cov-report=term-missing`: `returns.py` 100% line and branch (not gate evidence).

## Changed files

- `quicken_helper/orders/adapters/amazon/returns.py` (new)
- `tests/orders/adapters/amazon/test_returns.py` (new)

## Selection

- Rule: mirrored test file of the changed production file, plus test files that import it. No other test imports `returns`.
- Selection: `tests/orders/adapters/amazon/test_returns.py`.

## Commands

| Step | Command | Exit code |
|---|---|---|
| Format | `poetry run black --check` on the changed paths | 0 |
| Lint | `poetry run ruff check --no-fix` on the changed paths | 0 |
| Type check | `poetry run pyright` on the changed paths | 0 |
| Tests | launcher `pytest` suite with the selected file | 0 (16 passed) |
