# Task Check P3-T2

Timestamp: 2026-12-05T15-13
Task: [P3-T2] grocery repository over the storage database

## Changed files

- `quicken_helper/grocery/repository.py` (new: `SqlGroceryRepository`; 444 lines)
- `tests/grocery/test_grocery_repository.py` (new; 395 lines)

## Selection and rule

Rule: the mirrored test file of the changed production file, plus the test files that import the module it builds its tables from. Selection: `tests/grocery/test_grocery_repository.py`, `tests/grocery/test_grocery_migrations.py`.

## Commands

Command: `env -u VIRTUAL_ENV poetry run black <2 changed files>`
EXIT_CODE: 0
Output Summary: first run reformatted 2 files; the run after the type fix left 2 files unchanged.

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix <2 changed files>`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright <2 changed files>`
EXIT_CODE: 0 (0 errors, 0 warnings). A first run reported 2 errors (`reportArgumentType`: `RowMapping` passed to a `Mapping[str, object]` parameter); the two row helpers now take `RowMapping`, as `quicken_helper/categorization/records.py` does, and the three static steps were re-run clean.

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery/test_grocery_repository.py tests/grocery/test_grocery_migrations.py -q -p no:cacheprovider`
EXIT_CODE: 0
Output Summary: 18 passed, 0 failed.

## Acceptance

The named tests exist and pass: `test_money_columns_read_back_as_decimal`, `test_repeated_upsert_leaves_identical_rows`, `test_item_upsert_keyed_by_order_key_and_sequence`, `test_summary_upsert_keyed_by_transaction_key`, `test_price_cache_round_trip`, `test_judgment_cache_round_trip`, `test_corrections_insert`, `test_unit_price_and_cache_value_keep_six_fractional_digits`, `test_store_transaction_is_atomic`, `test_repository_construction_does_not_call_database`. Three further tests cover nullable columns, the pack size scale, and the default clock.

## Notes

- `test_store_transaction_is_atomic`: SQLAlchemy wraps an error raised while binding a parameter, so the call raises `sqlalchemy.exc.StatementError` whose `orig` is the `InvalidMoneyValueError`. The test asserts both, in the manner of `tests/storage/test_storage_types.py`, and that no item row and no summary row is stored.
- Pack size: a unit conversion result can hold more than four fractional digits, and the `ExactDecimal(18, 4)` column rejects a value that needs rounding. The repository rounds the pack size half-even to scale 4 before the write. The buckets are computed before storage and are not affected. `test_pack_size_is_stored_at_the_column_scale` covers the rule.
- The repository takes an injected clock for `analyzed_at`, `created_at`, and `corrected_at`.
