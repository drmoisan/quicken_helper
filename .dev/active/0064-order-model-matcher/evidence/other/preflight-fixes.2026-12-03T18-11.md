# Preflight Fixes

Timestamp: 2026-12-03T18-11
Plan: .dev/active/0064-order-model-matcher/plan.2026-12-03T12-07.md
Validator: mcp__drm-copilot__validate_orchestration_artifacts (artifact_type plan) after the fixes: ok.

## Fixes

1. [P1-T1] | unsatisfiable literal (parametrization scope) | `test_check_unverified_when_omitted` was parametrized over all eight check names, but spec.md `## Behavior` (construction rules table) defines an unverified condition only for `item_line_total`, `items_subtotal`, `order_total`, `charges_total`, and the `refund_item` bound (`identity`, `finite`, and `positivity` are never unverified). The parametrization now names those five checks; `test_check_passes` and `test_check_violation_raises` keep the eight names. Matches spec acceptance S-3 ("where the table defines one").
2. [P4-T1] | missing tag | The task leaves `test_handshake_lists_sorted_d3_methods` failing by design until [P4-T2] and already names its `expected-fail` evidence under `evidence/regression-testing/`; the `[expect-fail]` tag was added after the task ID per `## Expect-Fail Test Tasks` of the atomic-plan-contract skill. No assertion changed.
3. [P4-T2] | citation precision | "docstring counts updated" now names the two docstrings in `tests/sidecar/test_sidecar_contract.py` that state the method count: `drive_all_methods` and `test_dispatcher_messages_validate`. No assertion changed.
