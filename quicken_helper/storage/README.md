# Storage Package

This package holds the storage foundation shared by every package that persists data: the `Database` wrapper, the exact-decimal money type, the idempotent `upsert` helper, the per-package migration registry and runner, and engine selection. Repositories use SQLAlchemy Core; no ORM is used.

## Package Layout

A package that owns tables (for example `quicken_helper/orders/`) adds three modules and one provider entry:

- `schema.py`: the live `MetaData` and `Table` objects that repositories query.
- `migrations.py`: `PACKAGE = "quicken_helper.<name>"` and `register(registry)`, which calls `registry.register_package(PACKAGE, depends_on=(CORE_PACKAGE,))` and registers one `Migration(PACKAGE, version, description, upgrade)` per schema change.
- `repository.py`: a repository class whose constructor receives a `Database`; every method opens `database.transaction()` and uses `upsert` for idempotent writes. A repository never creates an engine.
- One entry in `MIGRATION_PROVIDERS` of `quicken_helper/storage/catalog.py`: the package's own `migrations.register`. No other shared file changes.

## Table Names

Table names carry the last segment of the owning package as a prefix, so two packages cannot collide: `orders_order`, `categories_definition_version`, `categorization_learned_rule`. The core package `quicken_helper.storage` owns `schema_migrations` and `storage_identity`.

## Migrations

- Versions start at 1 in each package's own namespace and must be contiguous; a duplicate or a gap fails at registry validation.
- Migrations are frozen DDL: an `upgrade` builds its own `MetaData` and `Table` objects or issues explicit DDL, and never imports the package's live `schema.py` tables, so a later schema edit cannot change an applied migration.
- Each migration runs in one transaction with its `schema_migrations` row; a failure rolls back that migration and stops the run.
- A database that holds a version the code does not know is refused with `SchemaAheadError`, and storage reports `schema_ahead`.
- Order: the core package first, then dependency order, ties broken by package name, then by version.

## Money

Money columns use `ExactDecimal(precision, scale)`: `NUMERIC(p, s)` on PostgreSQL and fixed-point decimal text on SQLite. Bind only `Decimal` values; a `float`, an `int`, or a value that needs rounding is rejected. Because SQLite stores money as text, aggregate, compare, and sort money in Python, not in SQL (no `SUM`, `ORDER BY`, or numeric comparison on a money column).

## Testing

Unit tests use `create_memory_database(registry)` from `quicken_helper.storage.database`, which builds an in-memory SQLite database shared by every thread and applies the given registry (for example `catalog.build_registry()` plus the package's own provider). Tests use no file database, no server, and no temporary files; PostgreSQL behavior is covered by integration-marked tests that run in CI only.
