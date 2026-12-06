# Preflight Fixes — plan revision 1.1 (OD-24)

Timestamp: 2026-12-05T13-24
Plan: .dev/active/0065-amazon-export-adapter/plan.2026-12-03T12-08.md
Command: single-pass preflight read of the plan against spec.md, user-story.md, and the tree; validation with mcp__drm-copilot__validate_orchestration_artifacts (artifact_type plan)
EXIT_CODE: 0
Output Summary: Three trivial defects fixed in task text; no task added, removed, or reordered. Substantive defects are returned separately in the preflight signal (PREFLIGHT: REVISIONS REQUIRED). The repository has no `scripts/dev_tools/validate_orchestration_artifacts.py`, so the installed MCP validator was used; it returned ok.

## Fixes

1. [P1-T2] | file-set clarification (mechanically necessary file) | `quicken_helper/orders/adapters/` does not exist; the task now names the package markers `quicken_helper/orders/adapters/__init__.py` and `quicken_helper/orders/adapters/amazon/__init__.py` as new files, consistent with OD-24 (no existing order-package module edited).
2. [P2-T2] | missing disposition of an existing assertion in a file already in the task's file set | `tests/sidecar/test_sidecar_contract.py` `LONG_RUNNING` must gain `orders.amazon.import`, because `test_contract_completeness` asserts `finished_result` and the `.finished.json` example exactly for names in that tuple; the contract session must inject a fake `import_amazon_export`. Both now stated in the task text.
3. [P4-T7] | citation correction | the self-review walk now also covers the `## Acceptance Criteria` items of `user-story.md`, which is an AC source file under Work Mode full-feature.
