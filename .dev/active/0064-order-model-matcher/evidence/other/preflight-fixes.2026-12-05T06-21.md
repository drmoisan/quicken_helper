# Preflight Fixes - Remediation Plan Cycle 1

Timestamp: 2026-12-05T06-21
Plan: .dev/active/0064-order-model-matcher/remediation-plan.2026-12-05T06-20.md
Result: PREFLIGHT: ALL CLEAR (proportionate mode; single pass)

## Fixes

1. `### Command Forms`, Scope bullet | literal-formatting / command shape | The two Scope forms used `git -C WT ...`. In an agent-isolated worktree the execution-environment brief (`## Command-Text Restrictions`, preferred-forms table) states the form `git <subcommand>` with no `cd` and no `-C`, and the runtime guard refuses some `git -C` forms. Replaced with `git status --porcelain` and `git diff --name-status HEAD`. The asserted listings are unchanged.

## Design Check (no new defects)

- Finding `orders-backend-stale-after-settings-update`, resolution (a) storage change rebuilds: [P1-T4] implements; `test_settings_update_storage_change_rebuilds_orders_backend` fails if broken.
- Resolution (b) sync start excludes in `orders.list`: [P1-T4]; `test_settings_update_sync_start_excludes_order_in_list`.
- Resolution (b) `orders.match.pair` refuses with `order_excluded`: [P1-T4]; `test_settings_update_sync_start_refuses_pair_with_order_excluded`.
- Failed update keeps the backend: [P1-T4] (call placed after the `try`); `test_failed_settings_update_keeps_orders_backend`.
- Storage-not-ready build caches nothing: unchanged `require_orders`; existing `test_orders_backend_built_once_and_storage_errors_are_invalid_state`.
- `drop_orders_backend` contract: [P1-T1]; `test_drop_orders_backend_rebuilds_on_next_require`.
