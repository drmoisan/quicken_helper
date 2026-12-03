# Preflight Fixes

Timestamp: 2026-12-03T18-13
Plan: .dev/active/0068-split-builder-review-screen/plan.2026-12-03T12-08.md
Signal: PREFLIGHT: ALL CLEAR (round 2; the fixes below are trivial and were applied in task text only)

## Round 1 Defects Confirmed Resolved

- P1-T5: SB12 and E8 item-flag tests (`test_item_low_confidence_flag_copied_from_result`, `test_item_review_flag_copied_from_result`, `test_unflagged_results_add_no_item_flags`) are present.
- P3-T2: `FlagReason` and `SplitMode` enum parity tests are present on the Python side (`test_flag_reason_schema_enum_matches_python_enum`, `test_split_mode_schema_enum_matches_python_enum`) and the TypeScript side (`flag_reason enum equals FLAG_REASONS`, `split_mode enum equals SPLIT_MODES`), with P1-T1 tests pinning the Python enumerations to SB12.
- P2-T2: SB20 strip and empty-clears tests (`test_set_tag_strips_surrounding_whitespace`, `test_set_tag_empty_clears_override`) are present.
- P3-T1: `transaction_keys` filter tests and the key-only logging test (`test_build_logs_flag_reasons_with_transaction_key_only`) are present.

## Fixes

1. [P3-T2] | existing-test citation missing from file list | The existing-test disposition states that the `test_handshake_lists_sorted_d3_methods` docstring count is updated, and that docstring states "16", but `tests/sidecar/test_sidecar_dispatcher.py` was not in the task's file list. Added it to the Files list (docstring wording only).
2. [P3-T2] | ambiguous task-check selection | Replaced "both pytest contract and dispatcher files, both Jest contract and protocol files" with the named files: `tests/sidecar/test_sidecar_contract.py`, `tests/sidecar/test_sidecar_contract_review.py`, `tests/sidecar/test_sidecar_dispatcher.py`, and the three Jest files the task names.
