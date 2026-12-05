# Task Check P3-T1

Timestamp: 2026-12-05T15-10
Task: [P3-T1] grocery migrations and catalog registration

## Changed files

- `quicken_helper/grocery/migrations.py` (new: `GROCERY_PACKAGE`, `PACK_SCALE`, `TABLE_NAMES`, `build_tables_v1`, `register`)
- `quicken_helper/storage/catalog.py` (edited: one import and the fourth element of `MIGRATION_PROVIDERS`)
- `tests/grocery/test_grocery_migrations.py` (new)
- `tests/storage/test_storage_catalog.py` (edited: `test_migration_providers_is_explicit_tuple`, `test_build_registry_registers_core_v1`)
- `tests/storage/test_storage_selection.py` (edited: `test_sqlite_default_opens_default_file_and_reports_ready`)
- `tests/storage/test_storage_postgres_integration.py` (edited: `test_postgres_migrations_apply_once`; CI-only integration lane, not run locally, pending integration CI)

## Selection and rule

Rule: the mirrored test files of each changed production file, plus the test files that import or name a changed module. Selection: `tests/grocery/test_grocery_migrations.py`, `tests/storage/test_storage_catalog.py`, `tests/storage/test_storage_selection.py`, `tests/storage/test_storage_selection_identity.py`, `tests/orders/test_migrations.py`, `tests/categorization/test_repository.py`, `tests/categories/test_categories_binding.py`. The integration lane file is excluded from local runs.

## Commands

Command: `env -u VIRTUAL_ENV poetry run black <6 changed files>`
EXIT_CODE: 0
Output Summary: 6 files left unchanged.

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix <6 changed files>`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright <6 changed files>`
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <selection> -q -p no:cacheprovider`
EXIT_CODE: 0
Output Summary: 62 passed, 0 failed.

## Acceptance

The five named tests exist in `tests/grocery/test_grocery_migrations.py` and pass: `test_grocery_migrations_are_registered`, `test_grocery_migrations_are_in_build_registry`, `test_migrations_create_the_five_grocery_tables`, `test_grocery_migration_changes_no_other_table`, `test_grocery_migrations_module_imports_only_storage_primitives`. The three updated local storage tests pass. The tests named as unchanged pass unchanged.

## Notes

- The item table carries the columns `transaction_key` and `description`, and the summary table carries `purchase_date` and `merchant`, because `GroceryLine` and `TransactionSummary` of Phase 1 hold those fields.
- `build_tables_v1` is exported for the repository of P3-T2, in the manner of `quicken_helper/categorization/migrations.py`.
