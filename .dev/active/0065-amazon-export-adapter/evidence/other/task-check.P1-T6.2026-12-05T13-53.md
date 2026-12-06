# Task Check — P1-T6

Timestamp: 2026-12-05T13-53
Command: env -u VIRTUAL_ENV poetry run black --check quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV poetry run pyright quicken_helper/orders/adapters tests/orders/adapters; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/orders/adapters/amazon/test_charges.py
EXIT_CODE: 0
Output Summary: Black 15 files unchanged (after one formatting rewrite of test_charges.py and a restart; the rounding test inputs were then changed to exact ties so the half-even rule is exercised); Ruff all checks passed; Pyright 0 errors; pytest selection 9 passed, 0 failed, including `test_zero_sum_shipment_yields_no_charge` and `test_charge_date_is_earliest_ship_date_of_group`. Debugging view with `--cov=quicken_helper.orders.adapters.amazon.charges --cov-branch --cov-report=term-missing`: `charges.py` 100% line and branch (not gate evidence).

## Changed files

- `quicken_helper/orders/adapters/amazon/charges.py` (new)
- `tests/orders/adapters/amazon/test_charges.py` (new)

## Selection

- Rule: mirrored test file of the changed production file, plus test files that import it. No other test imports `charges`.
- Selection: `tests/orders/adapters/amazon/test_charges.py`.

## Commands

| Step | Command | Exit code |
|---|---|---|
| Format | `poetry run black --check` on the changed paths | 0 |
| Lint | `poetry run ruff check --no-fix` on the changed paths | 0 |
| Type check | `poetry run pyright` on the changed paths | 0 |
| Tests | launcher `pytest` suite with the selected file | 0 (9 passed) |
