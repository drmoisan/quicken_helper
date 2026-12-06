# Task Check P1-T6 (remediation cycle 1)

Timestamp: 2026-12-06T00-49
Task: [P1-T6] finding 1 part (b), the eligibility handle from the stored categorizer result

## Changed files

- `quicken_helper/grocery/item_source.py`: `_eligibility` uses `classify_item` for a loaded `ITransaction` (an excluded outcome gives no handle and the stored result is not consulted) and otherwise `eligible_from_stored_result` with the stored result of the item for the active definition version; `grocery_items` indexes the stored results by item reference. The module constructs no transaction.
- `tests/grocery/test_grocery_item_source.py`: `test_eligibility_is_none_without_a_loaded_transaction` replaced by `test_eligibility_is_built_from_the_stored_result_without_a_loaded_transaction`; `test_eligibility_is_none_for_a_foreign_mapping_value` replaced by `test_foreign_mapping_value_counts_as_not_loaded`; new `test_eligibility_is_none_for_a_stored_exclusion` and `test_eligibility_is_none_for_a_correction_without_a_stored_result`.

## Selection and rule

Rule: the mirrored test file of the changed production file plus the test files that build or consume the handle. Selection: `tests/grocery/test_grocery_item_source.py`, `test_grocery_judge.py`, `test_grocery_wiring.py`.

## Commands

Command: `env -u VIRTUAL_ENV poetry run black --check quicken_helper/grocery/item_source.py tests/grocery/test_grocery_item_source.py`
EXIT_CODE: 0 (2 files would be left unchanged)

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix` on the same two files
EXIT_CODE: 0 (All checks passed!)

Command: `env -u VIRTUAL_ENV poetry run pyright` on the same two files
EXIT_CODE: 0 (0 errors)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery/test_grocery_item_source.py tests/grocery/test_grocery_judge.py tests/grocery/test_grocery_wiring.py`
EXIT_CODE: 0
Output Summary: 58 passed, 0 failed.

## Acceptance

- The task check passes on the three files. `test_eligibility_is_built_by_classify_item_for_a_loaded_transaction` and `test_eligibility_is_none_when_classify_item_excludes` pass unchanged; the second shows that a live exclusion gives no handle although a stored result without an exclusion exists.
