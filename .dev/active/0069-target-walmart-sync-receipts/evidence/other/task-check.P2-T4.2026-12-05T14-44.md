# Task Check [P2-T4]

Timestamp: 2026-12-05T14-44
Command: sh SCRATCH/issue-69-pycheck.sh <changed files> -- <selection> (Black --check, Ruff check --no-fix, Pyright on the changed files; launcher `pytest` suite over the selection); `git diff --name-status BASE -- quicken_helper/orders tests/orders`; `git status --porcelain -- quicken_helper/orders tests/orders`
EXIT_CODE: 0
Output Summary: Black 7 files would be left unchanged (a preceding `black` run reformatted one new test file); Ruff All checks passed!; Pyright 0 errors; pytest 681 passed, 0 failed (see Selection Run Correction; 12 pre-existing ResourceWarnings from `tests/categories/test_categories_binding.py`). The child 3 scope check lists only paths under `quicken_helper/orders/adapters/` and `tests/orders/adapters/`. Informational: `sync_history.py`, `sync_history_migrations.py`, and `catalog.py` 100% line and branch.

## Changed Files

- `quicken_helper/orders/adapters/sync_history_migrations.py` (new; package `quicken_helper.orders.adapters`, version 1 `create retailer_sync_history`, depends on the core package; imports only `quicken_helper.storage.migrations`)
- `quicken_helper/orders/adapters/sync_history.py` (new; `SyncHistoryRepository` with `read_all`, `record_success`, `record_failure`; `SyncCounts`, `SyncHistoryEntry`)
- `quicken_helper/storage/catalog.py` (modified: `sync_history_migrations.register` appended to `MIGRATION_PROVIDERS`)
- `tests/orders/adapters/test_sync_history.py` (new)
- `tests/storage/test_storage_catalog.py` (updated: `test_migration_providers_is_explicit_tuple` gains the new provider at the end; `test_build_registry_registers_core_v1` package set gains `quicken_helper.orders.adapters`; `test_core_migration_creates_storage_identity` unchanged)
- `tests/storage/test_storage_selection.py` (updated: `test_sqlite_default_opens_default_file_and_reports_ready` sorted `schema_versions` gain `SchemaVersion("quicken_helper.orders.adapters", 1)`)
- `tests/storage/test_storage_postgres_integration.py` (updated: `test_postgres_migrations_apply_once` run order gains `("quicken_helper.orders.adapters", 1)` after the orders version; `runner.applied` gains the adapters version between orders and core; integration lane, run only in CI, `(pending integration CI)`)

Literal counts: `MIGRATION_PROVIDERS` length 2 before ([P0-T4]) and 3 after; applied `schema_versions` `(quicken_helper.orders 1, quicken_helper.storage 1)` before and `(quicken_helper.orders 1, quicken_helper.orders.adapters 1, quicken_helper.storage 1)` after.

## Selection

Rule (`### Test Selections`): the mirrored and created tests; `tests/orders/adapters/test_adapters_source_scan.py` for the change under `quicken_helper/orders/adapters/`; every test file that imports `build_registry` or `MIGRATION_PROVIDERS` (directly or through the helpers `tests/sidecar/orders_harness.py`, `tests/storage/selection_fakes.py`, and `tests/orders/conftest.py`), except the integration-lane `tests/storage/test_storage_postgres_integration.py`.

- `tests/orders/adapters/test_sync_history.py`
- `tests/orders/adapters/test_adapters_source_scan.py`
- `tests/orders` (every test under the `tests/orders/conftest.py` helper, including `tests/orders/test_migrations.py` `test_child3_migrations_are_in_build_registry`, unchanged)
- `tests/storage/test_storage_catalog.py`
- `tests/storage/test_storage_selection.py`
- `tests/storage/test_storage_selection_identity.py`
- `tests/storage/test_storage_selection_invalid_settings.py`
- `tests/sidecar/test_sidecar_settings_orders_refresh.py`
- `tests/sidecar/test_sidecar_handlers_orders.py`
- `tests/sidecar/test_sidecar_handlers_orders_match.py`
- `tests/sidecar/test_sidecar_context.py`
- `tests/sidecar/test_sidecar_contract.py`
- `tests/categories/test_categories_binding.py` (`test_register_category_migrations_applies_with_core`, unchanged)

## Commands and Exit Codes

| Step | Command | Exit code |
|---|---|---|
| Format fix | `poetry run black quicken_helper/orders/adapters quicken_helper/storage/catalog.py tests/orders/adapters tests/storage` | 0 (1 file reformatted) |
| Lint fix | `poetry run ruff check --fix <P2-T4 files>` | 0 (no change) |
| Format | `poetry run black --check <files>` | 0 |
| Lint | `poetry run ruff check --no-fix <files>` | 0 |
| Type check | `poetry run pyright <files>` | 0 |
| Tests (first run) | `run-test-suite.sh pytest <selection>` with `tests/orders` listed after files inside it | 0 (196 passed; incomplete, see below) |
| Tests (corrected run) | `run-test-suite.sh pytest tests/orders <other selected files>` | 0 (681 passed) |
| Scope | `git diff --name-status BASE -- quicken_helper/orders tests/orders` and `git status --porcelain -- quicken_helper/orders tests/orders` | 0; every path under `quicken_helper/orders/adapters/` or `tests/orders/adapters/` |

## Selection Run Correction

The first run listed `tests/orders/adapters/test_sync_history.py` and `tests/orders/adapters/test_adapters_source_scan.py` before the directory `tests/orders`; pytest then collected only the listed files from that directory, so the run executed 196 tests instead of the whole selection. The selection was re-run with `tests/orders` listed first (the two files are inside it): 681 passed, 0 failed. The same 681 tests pass in the unit stage of the Phase 2 gate.

Named tests passing: `test_migration_creates_empty_table`, `test_success_writes_timestamp_counts_report_and_clears_error`, `test_not_imported_report_is_truncated_at_cap`, `test_failure_writes_error_and_keeps_last_success`, `test_rows_are_per_retailer`, `test_read_all_returns_one_entry_per_retailer_with_nulls_when_empty`, `test_sync_history_migrations_import_only_storage_primitives`; additional `test_failure_without_prior_row_has_no_success`, `test_counts_json_uses_protocol_names`; updated `test_migration_providers_is_explicit_tuple`, `test_build_registry_registers_core_v1`, `test_sqlite_default_opens_default_file_and_reports_ready`.
