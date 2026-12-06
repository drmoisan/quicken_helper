# Task Check — P2-T1

Timestamp: 2026-12-05T14-49
Command: env -u VIRTUAL_ENV poetry run black -q <six files>; sh SCRATCH/issue-68-static.sh <six files>; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/splits/test_splits_migrations.py tests/storage/test_storage_catalog.py tests/storage/test_storage_selection.py tests/orders/test_migrations.py tests/categorization/test_repository.py tests/storage/test_storage_selection_identity.py tests/categories/test_categories_binding.py tests/test_import_side_effects.py
EXIT_CODE: 0
Output Summary: Black 0 (6 files unchanged), Ruff 0 findings, Pyright 0 errors; pytest 67 passed / 0 failed, including the seven named tests of the task (`test_review_state_check_accepts_each_state` over three states) and the three updated existing tests. `quicken_helper/splits/migrations.py` is 178 lines.

## Changed files

- quicken_helper/splits/migrations.py (new): `SPLITS_PACKAGE`, `TABLE_NAMES`, `REVIEW_STATES`, frozen `build_tables_v1`, `_create_splits_v1`, `register`.
- quicken_helper/storage/catalog.py: module-level `splits_migrations` import; `splits_migrations.register` appended to `MIGRATION_PROVIDERS`.
- tests/splits/test_splits_migrations.py (new).
- tests/storage/test_storage_catalog.py: `test_migration_providers_is_explicit_tuple` (tuple, import, docstring) and `test_build_registry_registers_core_v1` (package set, docstring) updated.
- tests/storage/test_storage_selection.py: `test_sqlite_default_opens_default_file_and_reports_ready` gains `SchemaVersion("quicken_helper.splits", 1)` between orders and core.
- tests/storage/test_storage_postgres_integration.py: `test_postgres_migrations_apply_once` gains the splits entry in the run-order list and the applied-version tuple (integration lane, CI only, not run locally).

## Selection

Rule: the new test file plus every test file the task names (catalog importers and `build_registry()` callers) except the integration-lane file `tests/storage/test_storage_postgres_integration.py`. Helper modules named in the task (`tests/orders/conftest.py`, `tests/sidecar/orders_harness.py`, `tests/categorization/categorization_storage_support.py`, `tests/storage/selection_fakes.py`) are not test files; their consumers run at the phase gate.

## Commands

| Step | Command | Exit code |
|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check <six files>` | 0 |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix <six files>` | 0 (`All checks passed!`) |
| Type check | `env -u VIRTUAL_ENV poetry run pyright <six files>` | 0 (0 errors) |
| Tests | launcher `pytest` with the eight files above | 0 (67 passed) |

## Design notes

- `split_line_items` has a composite foreign key to `split_lines` (`transaction_key`, `position`) with ON DELETE CASCADE, so deleting a build removes its lines and their item allocations; the cascade test asserts both.
- `build_tables_v1` is shared with the repository (P2-T2), following the categorization package precedent.
