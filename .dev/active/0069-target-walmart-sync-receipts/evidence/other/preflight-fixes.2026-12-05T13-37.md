# Preflight Fixes

Timestamp: 2026-12-05T13-37
Plan: .dev/active/0069-target-walmart-sync-receipts/plan.2026-12-03T12-09.md
Command: single-pass preflight (revision 1, owner directive OD-25)
EXIT_CODE: 0
Output Summary: three trivial defects fixed in task text; one substantive defect returned to the planner.

## Fixes

1. [P2-T4] | citation correction (unnamed asserting test) | The integration-lane entry now names `test_postgres_migrations_apply_once` in `tests/storage/test_storage_postgres_integration.py` and states both updated assertions: the first-apply run-order list gains `("quicken_helper.orders.adapters", 1)` after the orders version (package order is core, then by name), and the sorted `runner.applied` tuple gains `SchemaVersion("quicken_helper.orders.adapters", 1)` between the orders and core versions. Disposition unchanged (updated; CI only).
2. [P3-T3] | citation correction (wrong file) | `test_handshake_lists_sorted_d3_methods` is attributed to `tests/sidecar/test_sidecar_dispatcher.py`, where it is defined; `test_every_example_validates` and `test_dispatcher_messages_validate` are attributed to `tests/sidecar/test_sidecar_contract.py`. Disposition unchanged.
3. [P3-T1] | wording aligned with spec `### Python: sidecar` | The new `SidecarServices` fields `credential_store` and `sync_history` are stated as zero-argument factory callables whose production default functions build nothing at import time, matching the spec ("injected credential store and sync-history repository factories") and the module rule of `quicken_helper/sidecar/context.py` that nothing is constructed at import time. No assertion changes.
