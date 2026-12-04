# Preflight Fixes (version 1.1, final preflight round)

Timestamp: 2026-12-04T23-17
Plan: .dev/active/0064-order-model-matcher/plan.2026-12-03T12-07.md
Validator: mcp__drm-copilot__validate_orchestration_artifacts (artifact_type plan) ok before and after the fixes; `scripts/dev_tools/validate_orchestration_artifacts.py` does not exist in this repository.

## Fixes

1. [P2-T1] | incorrect statement of asserted order (intent unchanged) | `MigrationRunner.applied` returns `tuple(sorted(...))` of `SchemaVersion` (`@dataclass(order=True)`, sorted by package name), and the selector reports `schema_versions` from `runner.applied(database)` (`quicken_helper/storage/selection.py`). `quicken_helper.orders` sorts before `quicken_helper.storage`, so the updated `schema_versions` assertion of `test_sqlite_default_opens_default_file_and_reports_ready` lists the orders versions first and core version 1 last. The text previously stated core first.
2. [P2-T1] | incorrect statement of asserted order (intent unchanged) | `test_postgres_migrations_apply_once`: `first` is the `ordered()` run order of `MigrationRunner.apply` (core first, by `_package_order`), and `runner.applied` is the sorted order (orders first). The text "updated in the same way" was replaced with the two orders, and the docstring update ("The core migration applies once") is named.
3. ## Execution Terms | citation precision | `quicken_helper/storage/errors.py` imports `quicken_helper.storage.migrations` and `quicken_helper.storage.selection` inside `TYPE_CHECKING`; the import-direction statement now says "at run time" and "outside its `TYPE_CHECKING` block". The no-cycle conclusion is unchanged.
4. [P0-T1] | unverifiable confirmation step | The existing `child1-binding` artifact records its base by derivation (no commit identifier), so the reuse condition now states how the base is confirmed: the committer date of the current merge base precedes the artifact's `Timestamp:`, and no path under `quicken_helper/storage/`, `quicken_helper/settings/`, or `quicken_helper/sidecar/` differs from that merge base to the integration tip.

## Verified Without Change

- `quicken_helper/storage/catalog.py`: `MIGRATION_PROVIDERS` is `(register,)`; `build_registry()` iterates it; the only production importer is `quicken_helper/sidecar/foundation_services.py` inside `FoundationServices.selector()`.
- `quicken_helper/storage/migrations.py` and `types.py` import only `quicken_helper.storage.errors` at run time; no cycle with a module-level `catalog` import of `quicken_helper.orders.migrations`.
- `MigrationRegistry.ordered()` places `quicken_helper.storage` first (`_package_order` key), so the updated `test_build_registry_registers_core_v1` and `test_child3_migrations_are_in_build_registry` assertions hold.
- Dispositions: `test_schema_ahead_reports_state` (asserts the `quicken_helper.future` detail), `test_storage_selection_identity.py` (`schema_versions != ()`), `selection_fakes.py`, `test_sidecar_foundation_services.py` (state assertions; `test_foundation_modules_defer_keyring_and_psycopg_imports` scans `catalog.py` for `keyring` and `psycopg` only), `test_sidecar_settings_handlers.py` and `test_sidecar_contract.py` (`StorageStatus` literals) are unaffected.
- Counts: 22 Python production files (18 new, 4 modified), 7 TypeScript production files, three updated local storage tests.
