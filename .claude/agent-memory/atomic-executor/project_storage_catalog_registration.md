---
name: storage-catalog-registration
description: Epic all-in-one-helper children that own tables must edit child 1's storage/catalog.py MIGRATION_PROVIDERS and its pinned test; plans that forbid editing child 1 files block
metadata:
  type: project
---

A package that owns tables registers its migrations by adding `<pkg>.migrations.register` to `MIGRATION_PROVIDERS` in `quicken_helper/storage/catalog.py`. `tests/storage/test_storage_catalog.py` pins that tuple to `(catalog.register,)` and the registry versions to core v1 only, so both tests need updating.

Order trap: `MigrationRunner.apply` returns `ordered()` order (core first), but `runner.applied` and the selector's `schema_versions` are sorted by package name, so `quicken_helper.orders` (and any package sorting before `storage`) comes before core v1. Also update `tests/storage/test_storage_selection.py` `test_sqlite_default_opens_default_file_and_reports_ready` and the integration `test_postgres_migrations_apply_once`.

**Why:** Child 3 (#64) plan listed child 1 files as never edited; executing it would have left production without orders tables, and applying migrations separately makes the next storage probe report `schema_ahead`. Run stopped at [P0-T1] on 2026-12-04.

**How to apply:** At preflight or Phase 0 of any epic child with a `migrations.py` (children 4 to 7), check the plan names `catalog.py` and `test_storage_catalog.py` with dispositions; if not, raise it as a substantive defect.
