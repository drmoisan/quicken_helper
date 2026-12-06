# Preflight Fixes — plan revision 1.2 (confirming preflight)

Timestamp: 2026-12-05T13-32
Plan: .dev/active/0065-amazon-export-adapter/plan.2026-12-03T12-08.md
Command: single-pass confirming preflight read of the plan against spec.md, user-story.md, and the tree; validation with mcp__drm-copilot__validate_orchestration_artifacts (artifact_type plan)
EXIT_CODE: 0
Output Summary: The five defects of the prior preflight are resolved in revision 1.2. Two trivial defects were fixed in the task text of P3-T2; no task was added, removed, or reordered, and no substantive defect remains. The repository has no `scripts/dev_tools/validate_orchestration_artifacts.py`, so the installed MCP validator was used; it returned ok.

## Prior defects verified as resolved

- P2-T2 and P3-T1 ordering: the `MethodMap` and `methodNameRecord` entries and the updates to `v1-methods.test.ts` (`METHOD_NAMES lists the thirty-one v1 methods`, `expectedCount` 31), `protocol-v1.contract.test.ts` (`methodFixtures`, `method map keys equal the method schema files`), and `channels.test.ts` (`toHaveLength(28)`) are in P2-T2, together with the new schema file. P3-T1 adds only the `TaskMethod` literal.
- P1-T3: `test_parse_quantity_rejects_zero_negative_and_fraction` and `test_read_rows_checks_cancellation_every_batch` are named.
- P1-T5: the order-date, grouping, sentinel, shipping-sentinel, and gift-flag tests are named.
- P1-T6: `test_charge_date_is_earliest_ship_date_of_group` is named.
- P2-T1: the import-result, read-progress, and between-file cancellation tests are named.

## Fixes

1. [P3-T2] | missing disposition of an existing test that renders the changed default | `tests/desktop/renderer/app.test.tsx` test `renders the Orders view inside the Merge provider` renders the default `ORDER_SOURCES` and asserts `api.statusListeners.size` is 2. The task now names it as unchanged, with the reason: `useSidecarTask` subscribes only when a task starts, so the panel adds no listener on mount.
2. [P3-T2] | acceptance wording does not name how already-specified behavior is proven | the Behavior line of the same task already fixes the `openFile` filter literal and the saved-orders-remain text after a cancel or failure. The acceptance now states that the selection test asserts the filter and that the cancel and error tests assert that text. The task's files, design, and behavior are unchanged.
