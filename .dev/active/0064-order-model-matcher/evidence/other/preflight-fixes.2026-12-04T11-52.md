# Preflight Fixes

Timestamp: 2026-12-04T11-52
Plan: .dev/active/0064-order-model-matcher/plan.2026-12-03T12-07.md
Validator: mcp__drm-copilot__validate_orchestration_artifacts (artifact_type plan) passes. The repository Python CLI route (`python -m scripts.dev_tools.validate_orchestration_artifacts plan`) exits 1 with `No module named 'scripts.dev_tools'`; the module does not exist in this repository, so the MCP validator is the available route.

## Fixes

1. [P4-T2] | stale count pin not named | The module docstring of `tests/sidecar/test_sidecar_contract.py` also states "all 16 methods". The task text now lists the module docstring with the `drive_all_methods` and `test_dispatcher_messages_validate` docstrings whose method counts are updated. No assertion changed.
2. `## Open Questions / Notes` (S-34) | AC wording mapping | S-34 names `FakeQuickenHelperApi`, while [P5-T2] tests `OrdersView` over `createFakeMergeApi`. A note now records that `OrdersView` reads the bridge only through the Merge port, that `FakeQuickenHelperApi` serves the `App` tests of [P5-T3] with the orders defaults of [P5-T2], and that the S-34 behaviors are unchanged. No task or assertion changed.

## Substantive defect returned (not fixed in place)

- [P2-T2] | task ordering | `match_repository.py` (`replace_auto_results(result: MatchResult)`, `pin`, `unpin(target)`) and `test_match_repository.py` need `TargetRef`, `MatchPair`, `ReviewItem`, and `MatchResult`, which [P3-T1] creates in `matching/targets.py` and `matching/assign.py`.
