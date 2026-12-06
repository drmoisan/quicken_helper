# Preflight Fixes

Timestamp: 2026-12-05T14-20
Plan: .dev/active/0068-split-builder-review-screen/plan.2026-12-03T12-08.md
Scope: Phases 1 to 5 of plan version 0.5, confirming single-pass preflight after the one planner revision.

## Fixes

1. [P2-T1] | path correction (validator-blind: test basename collision) | `tests/splits/test_migrations.py` renamed in the task text to `tests/splits/test_splits_migrations.py`. Pytest runs in the default import mode (`pyproject.toml` sets no `--import-mode`) and no directory under `tests/` has an `__init__.py`, so a second `test_migrations.py` beside `tests/orders/test_migrations.py` fails collection with an import file mismatch. The tests named in the task and their assertions are unchanged.
2. [P2-T2] | path correction (same class) | `tests/splits/test_repository.py` renamed to `tests/splits/test_splits_repository.py`, because `tests/categorization/test_repository.py` exists. Tests and assertions unchanged.
3. [P2-T4] | path correction (same class) | `tests/splits/test_service.py` renamed to `tests/splits/test_splits_service.py`, because `tests/categorization/test_service.py` exists. Tests and assertions unchanged.
4. Preamble `Resolved upstream symbols` | citation correction | `MigrationRegistry`, `Migration`, and `CORE_PACKAGE` are defined in `quicken_helper.storage.migrations` (`catalog.py` re-exports them). The preamble now names that module and states that `quicken_helper/splits/migrations.py` imports from it, because `catalog.py` imports the provider modules at module level and an import from `catalog.py` would be circular. Precedent: `quicken_helper/orders/migrations.py` imports from `quicken_helper.storage.migrations`.
5. [P4-T2] | missing existing-test disposition (unchanged, unaffected) | Added `tests/desktop/renderer/mount.test.tsx` (renders `App` without the bridge, so `MergeApiProvider` and `ReviewView` are not mounted) and `tests/desktop/renderer/main.test.tsx` (mocks `mountApp`) to the unchanged dispositions.

## Validator

- MCP `validate_orchestration_artifacts` (`artifact_type: plan`): ok before and after the fixes.
- Repository Python CLI `scripts/dev_tools/validate_orchestration_artifacts.py`: not present in this repository; not run.
