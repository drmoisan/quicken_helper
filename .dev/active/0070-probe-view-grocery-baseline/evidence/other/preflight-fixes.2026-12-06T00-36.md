# Preflight Fixes: remediation cycle 1 (#70)

Timestamp: 2026-12-06T00-36
Plan: .dev/active/0070-probe-view-grocery-baseline/remediation-plan.2026-12-06T00-08.md

## Validator

- `mcp__drm-copilot__validate_orchestration_artifacts` with `artifact_type: "plan"`: ok.

## Fixes

1. Task: [P1-T2], existing-test dispositions.
   - Defect class: trivial (incorrect disposition of one existing test in the task's own test file; the acceptance condition and the design are unchanged).
   - Finding: `test_item_upsert_keyed_by_order_key_and_sequence` in `tests/grocery/test_grocery_repository.py` was listed as unchanged "because each store call holds the full line set of its key". Its first store call holds three lines that share one transaction key (the helper `make_line` gives every line the same transaction key), and its second store call holds only the replacement line. Under the replace rule of Binding Decisions (finding 3) the second call removes the other two rows, so the test's unchanged assertion of three stored rows could not pass.
   - Change made: the disposition now states that the test is updated in its Act step only (the second store call passes the full line set of the transaction key); its assertions are unchanged. No task was added, removed, or reordered.

## Design check

Each finding of the inputs file has an implementing task and a test that fails when the rule is broken: finding 1 part (a) P1-T4, part (b) P1-T5 to P1-T7; finding 2 P1-T1; finding 3 P1-T2 and P1-T3; finding 4 P2-T1 and P2-T2; FR-17 note P1-T8. No substantive defect was found.
