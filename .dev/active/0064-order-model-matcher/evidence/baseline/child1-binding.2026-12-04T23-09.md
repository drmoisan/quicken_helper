# Child 1 Binding Record ([P0-T1])

Timestamp: 2026-12-04T23-09
Command: Read of quicken_helper/storage/*.py, quicken_helper/settings/*.py, quicken_helper/sidecar/context.py, quicken_helper/sidecar/foundation_services.py, quicken_helper/sidecar/dispatcher.py, desktop/shared/protocol/v1-methods.ts, tests/storage/test_storage_catalog.py; find contracts/sidecar-protocol/v1 -name "*.schema.json"; git status --porcelain (before and after)
EXIT_CODE: 0
Output Summary: every OD10 name binds to a child 1 symbol and no sync-start fallback is needed; production migration registration requires an entry in MIGRATION_PROVIDERS of the child 1 file quicken_helper/storage/catalog.py, which the plan lists as never edited (see Registry Registration Finding); N_METHODS 19, N_SCHEMAS 24, N_ALLOWLIST 16, N_MODULES 11.

Base: merge base of origin/epic/all-in-one-helper-integration and HEAD (the integration tip with child 1 merged).

## Bindings

| Plan name | Child 1 symbol | Notes |
|---|---|---|
| `PROVIDER` | `quicken_helper.storage.database.Database` | `transaction()` returns `engine.begin()` (commit on success, rollback on raise); attribute `engine`; `dialect_name`. Production instance: `default_foundation().selector().database()` (`quicken_helper.sidecar.foundation_services`), which raises `quicken_helper.storage.errors.StorageUnavailableError` when storage is not ready; `storage_error_to_rpc` maps that error to -32002 with `required` `storage`. |
| `REGISTRY` | `quicken_helper.storage.migrations.MigrationRegistry` (`register_package(package, *, depends_on)`, `register(Migration)`), `Migration(package, version, description, upgrade)`, `CORE_PACKAGE` | Ordering rule: core package first, then dependency order, ties by package name, then version; versions contiguous from 1 per package. Migrations are frozen DDL (an `upgrade` never imports live `schema.py` tables). Runner: `MigrationRunner(clock=...).apply(database, registry)`; it refuses a database holding versions the registry lacks (`SchemaAheadError`). Production registry: `quicken_helper.storage.catalog.build_registry()`, which runs each function of `MIGRATION_PROVIDERS`. |
| `MONEY` | `quicken_helper.storage.types.ExactDecimal(precision, scale)` | Decimal text on SQLite, `NUMERIC(p, s)` on PostgreSQL; binds `Decimal` only; a value needing rounding at `scale` raises `InvalidMoneyValueError`; values are quantized to `scale` on write. |
| `MEMORY_ENGINE` | `quicken_helper.storage.database.create_memory_database(registry=None, *, clock=None)` (engine: `quicken_helper.storage.engines.create_memory_engine()`) | In-memory SQLite through `StaticPool`; a new database per call; applies the given registry. |
| `SETTINGS` | `quicken_helper.settings.model.Settings` (frozen dataclass, constructible in memory as `Settings()` or with `orders=OrdersSettings(sync_start_date=...)`); production read through `SidecarServices.read_settings()` returning `quicken_helper.settings.store.SettingsSnapshot` (`settings`, `source`, `errors`) | In-memory store form also available: `SettingsStore(path=..., file_system=InMemorySettingsFileSystem())`. Not constructible only from a file. |
| `SYNC_START` | `Settings.orders.sync_start_date` (`quicken_helper.settings.model.OrdersSettings`, default `date(2025, 1, 1)`) | Accessor exists; the OD10 fallback is not needed. |
| Transaction helper | `Database.transaction()`; `quicken_helper.storage.upsert.upsert(connection, table, rows, *, key_columns, update_columns=None)` | |
| PostgreSQL test engine factory | none | `quicken_helper/storage/postgres_container.py` holds a Docker container helper and no test engine factory; the PostgreSQL variant of [P2-T2] therefore records a deviation. |

Child 1 changes to the sidecar: `SidecarServices` gained `read_settings`, `update_settings`, and `storage_status` fields (defaults in `quicken_helper/sidecar/foundation_services.py`); `SidecarState` is unchanged; the dispatcher merges `SETTINGS_HANDLERS`; module `foundation_services.py` and `handlers_settings.py` were added.

## Registry Registration Finding

- `quicken_helper/storage/README.md` (`## Package Layout`) and the child 1 spec (`### quicken_helper/storage/catalog.py`) state that a downstream package registers its migrations by adding its `migrations.register` to `MIGRATION_PROVIDERS` in `quicken_helper/storage/catalog.py`. `build_registry()` is the registry the storage selector applies on every probe.
- `tests/storage/test_storage_catalog.py` pins that tuple: `test_migration_providers_is_explicit_tuple` asserts `providers == (catalog.register,)`, and `test_build_registry_registers_core_v1` asserts the registry versions equal the core version 1 only.
- Without the catalog entry, the production database has no `orders` tables. Applying the orders migrations separately on the selector's database records `quicken_helper.orders` versions in `schema_migrations`; the next probe applies `build_registry()`, which lacks them, and storage reports `schema_ahead`.

## Counts

- `N_METHODS` = 19 (keys of the `Dispatcher` handler table): `system.handshake`, `system.ping`, `system.shutdown`, `task.cancel`, `session.load_qif`, `session.load_excel`, `session.save`, `convert.run`, `match.transactions.run`, `match.transactions.list`, `match.transactions.pair`, `match.transactions.unpair`, `match.categories.run`, `match.categories.list`, `match.categories.pair`, `match.categories.unpair`, `settings.get`, `settings.update`, `storage.status`.
- `N_SCHEMAS` = 24 (`*.schema.json` under `contracts/sidecar-protocol/v1/`, the `rglob` pin of `tests/sidecar/test_sidecar_contract.py`): `common`, `envelope`, `errors`; 19 method schemas (one per method above); notifications `task.finished`, `task.progress`.
- `N_ALLOWLIST` = 16 (`methodNameRecord` keys without `system.*`): the 19 methods above minus `system.handshake`, `system.ping`, `system.shutdown`.
- `N_MODULES` = 11 (`quicken_helper/sidecar/*.py`): `__init__`, `__main__`, `context`, `dispatcher`, `foundation_services`, `framing`, `handlers_match`, `handlers_session`, `handlers_settings`, `payloads`, `tasks`.

## Working Tree

`git status --porcelain` before this task: empty. After: only this file under `FEATURE/evidence/`.
