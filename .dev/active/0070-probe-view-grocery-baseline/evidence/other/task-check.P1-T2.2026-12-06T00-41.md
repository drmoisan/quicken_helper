# Task Check P1-T2 (remediation cycle 1)

Timestamp: 2026-12-06T00-41
Task: [P1-T2] finding 3, the repository port and its SQL and fake implementations

## Changed files

- `quicken_helper/grocery/ports.py`: `GroceryRepository.store_transaction` states the removal of absent rows; new operation `delete_transactions`.
- `quicken_helper/grocery/repository.py`: `SqlGroceryRepository.store_transaction` removes the stored rows of the transaction key that are absent from the new line set inside the transaction block of the upserts; new `delete_transactions`.
- `tests/grocery/grocery_fakes.py`: `FakeRepository` implements both and records `delete_calls`.
- `tests/grocery/test_grocery_repository.py`: five new tests; the Act step of `test_item_upsert_keyed_by_order_key_and_sequence` passes the full line set (assertions unchanged), as the preflight fix record states.

## Selection and rule

Rule: the mirrored test file of each changed production file plus every test file that imports the changed port or the changed fake. Selection: `tests/grocery/`.

## Commands

Command: `env -u VIRTUAL_ENV poetry run black --check quicken_helper/grocery/ports.py quicken_helper/grocery/repository.py tests/grocery/grocery_fakes.py tests/grocery/test_grocery_repository.py tests/grocery/test_grocery_ports.py`
EXIT_CODE: 0 (5 files would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix` on the same five files
EXIT_CODE: 0 (All checks passed!)

Command: `env -u VIRTUAL_ENV poetry run pyright`
EXIT_CODE: 0 (0 errors, 0 warnings, 0 informations; repository-wide run)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery/`
EXIT_CODE: 0
Output Summary: 421 passed, 0 failed.

## Acceptance

- The task check passes on `tests/grocery/`; Pyright reports 0 errors, so `test_fakes_satisfy_each_protocol` holds for the extended `FakeRepository`.
