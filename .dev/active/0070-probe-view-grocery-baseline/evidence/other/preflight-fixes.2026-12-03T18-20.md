# Preflight Fixes

Timestamp: 2026-12-03T18-20
Plan: .dev/active/0070-probe-view-grocery-baseline/plan.2026-12-03T12-09.md

## Fixes

1. [P2-T2] | stale docstring citation | The task now updates the method count stated in the `dispatcher.py` module docstring and in the `_handlers` entry of the `Dispatcher` docstring. It also updates the docstring count of `test_handshake_lists_sorted_d3_methods`, which the plan had marked "unchanged text" although its docstring states 16. `probe.run` is inserted in sorted position in `D3_METHODS`. The assertions are unchanged.
2. [P4-T2] | stale docstring citation | The same docstring count updates are applied for the grocery registration. The disposition of `D3_METHODS` now names the five grocery names in sorted position, where it had stated only the comment count. The assertions are unchanged.
3. [P5-T4] | literal completion | The new `probeViewProductionFiles` and `groceryViewProductionFiles` lists are spread into the list that builds `perFileThresholds` in `jest.config.cjs`, as the existing `convertViewProductionFiles` and `mergeProductionFiles` lists are. Without the spread the lists have no effect. The assertions are unchanged.
4. [P6-T7] | citation correction | The task names the template source (`resolve_policy_audit_template_asset` with selectors `template`, `code-review-template`, and `feature-audit-template`), which the orchestrator stages under `SCRATCH/templates/` before Phase 6. This matches the completed plans of features 49 and 60. When the templates are absent, the stop is recorded in `evidence/other/execution-stop.<timestamp>.md` in place of a `BLOCKED` token, which is reserved for preflight. The assertions are unchanged.
