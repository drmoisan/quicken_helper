# Preflight Fixes

Timestamp: 2026-12-04T12-07
Plan: .dev/active/0064-order-model-matcher/plan.2026-12-03T12-07.md
Validator: mcp__drm-copilot__validate_orchestration_artifacts (artifact_type plan) returns ok after the fixes below. The repository has no `scripts.dev_tools` Python CLI, so the MCP validator is the only available route; this is recorded as a note, not a defect.
Round-5 defect: resolved. `matching/targets.py` and `matching/assign.py` (`TargetRef`, `MatchPair`, `ReviewItem`, `MatchResult`, `Rejection`) are created in [P1-T3], before [P2-T2]; both package `__init__.py` files are docstring-only and `test_package_inits_import_nothing` asserts it. No task check or phase gate depends on a symbol, module, fixture, or test created by a later task.

## Fixes

1. [P1-T2], [P2-T2], [P3-T2], `## Acceptance Traceability` | test base-name collision (validator-blind) | `tests/` has no `__init__.py`, so pytest imports test modules by base name. The prepared sibling plans create `tests/orders/adapters/amazon/test_adapter.py` (#65), `tests/categorization/test_repository.py` and `test_service.py` (#66), and `tests/splits/test_repository.py` and `test_service.py` (#68). The plan's files are renamed with a package infix: `tests/orders/test_orders_adapter.py`, `tests/orders/test_orders_repository.py`, `tests/orders/matching/test_orders_match_service.py`. Test names and assertions are unchanged.
2. `## Execution Terms` (Test rules), [P3-T1] | import form of a shared support module | `tests/orders/matching/test_match_properties.py` imports `tests/orders/strategies.py` from a parent directory; Pyright strict does not resolve a bare `strategies` import there. The plan now states that test modules under `tests/orders/matching/` import it as `tests.orders.strategies`, and records the base-name uniqueness rule. No assertion changed.
3. [P4-T2] | acceptance wording against untracked files | The `BASE`-anchored `git diff --name-status` lists nothing for untracked new files. The condition now states that the diff lists no entry other than `A` (no pre-existing method or example file modified or deleted) and that `git status --porcelain` shows `??` entries for exactly the six new schemas and thirteen new examples. The asserted outcome is unchanged.
4. [P4-T1] | coverage path of the changed `context.py` default | `test_orders_backend_uses_default_sync_start` now states that it builds the backend through the default orders-backend factory of `SidecarServices` (with `PROVIDER` over a `MEMORY_ENGINE` engine), so the new default-factory lines of `context.py` are measured and the [P6-T3] per-file comparison against the `Phase 0 baseline` can pass. The asserted values (2024-12-31 excluded, 2025-01-01 not excluded) are unchanged.
5. [P2-T4], [P3-T3], [P4-T3] | phase-gate union | `tests/test_import_side_effects.py` walks every `quicken_helper` module and is affected by each phase's new modules; it was in the [P1-T4] union only and is now named in the later unions with disposition unchanged.
6. `## Pre-Mortem` (Coverage) | missing risk note | The `--compare` step of [P6-T2] also compares repository totals; when the Jest `Phase 0 baseline` total is 100% line and branch, every uncovered line or branch of the new TypeScript files fails it. The bullet now records this and that each task closes its uncovered branches before its phase gate.

## Owner directives

OD-13, OD-14, OD-19, OD-20 (`extra_planner_revision`) were refused for this preflight run: they grant planner revisions and do not apply to preflight.
