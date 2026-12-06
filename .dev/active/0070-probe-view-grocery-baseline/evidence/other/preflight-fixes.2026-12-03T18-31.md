# Preflight Fixes

Timestamp: 2026-12-03T18-31
Plan: .dev/active/0070-probe-view-grocery-baseline/plan.2026-12-03T12-09.md

Confirming preflight after the single permitted planner revision. Fixes are in task text only; no task was added, removed, or reordered.

## Fixes

1. [P2-T1] | missing existing-test disposition (validator-blind class) | `test_sidecar_modules_import_no_network_or_schema_module` in `tests/sidecar/test_sidecar_main.py` asserts the number of `quicken_helper/sidecar/*.py` files, which is 9 at `BASE`. Adding `handlers_probe.py` makes it 10, so the task now names the test and updates its file count to 10. The denied-import assertion is unchanged, and the meaning of the test (every sidecar module is counted and none imports a denied module) is kept.
2. [P4-T1] | missing existing-test disposition (validator-blind class) | The same test is updated to a file count of 12 for `payloads_grocery.py` and `handlers_grocery.py`. The denied-import assertion is unchanged.
3. [P5-T4] | existing-test disposition clarification | `app.status-banner.test.tsx` queries role `status` without a name, and `app.test.tsx` queries role `tab` by the names `Transactions` and `Categories`. The task now states that these tests pass unchanged and that the Probe and grocery views therefore render no role `status` element (including an `output` element) and no `tab` with either name. The acceptance condition, that the three App test files pass, is unchanged.
