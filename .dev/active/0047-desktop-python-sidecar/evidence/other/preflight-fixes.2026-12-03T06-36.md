# Preflight Fixes (round 2)

Timestamp: 2026-12-03T06-36
Plan: .dev/active/0047-desktop-python-sidecar/plan.2026-12-03T01-04.md
Validator: mcp__drm-copilot__validate_orchestration_artifacts (artifact_type plan) ok before and after the fixes; the plan has 18 canonical tasks and 160 physical lines.

## Fixes

1. [P1-T2] existing-test disposition | citation correction (incomplete enumeration) | Added `test_extract_decimal_max_from_rows_returns_max`, `test_extract_string_field_from_rows_single_distinct_value`, and `test_extract_string_field_from_rows_keeps_first_seen_order` of `tests/data_model/excel/test_excel_transaction.py` to the unchanged list. Reason: the file holds nine test functions and the task listed six; the three omitted tests exercise row-field helpers that the task does not change, so their disposition is unchanged.
2. [P1-T2] task text | clarification of an existing plan rule | The task now states that the loops and non-trivial branches of `build_transaction_no_splits` and `build_transaction_with_splits` receive intent and decision comments, as the code rules of `## Execution Terms` already require. Reason: both builders contain loops without intent comments today, and the [P4-T4] self-review would report the edited functions.

## Round-1 Defects Re-Checked

All six round-1 design-check defects are addressed in task text: [P2-T1] `test_cancel_finished_task_returns_32005` and `test_progress_fraction_clamped_to_one`; [P2-T2] `test_save_without_required_session_returns_32002`; [P2-T3] `test_unpair_unpaired_row_returns_current_pairs` and `test_categories_run_cancelled_after_auto_match`; [P3-T1] cache-hit parametrization of `test_load_drops_sessions_then_list_returns_32002`, the WARNING assertion in `test_client_notification_writes_nothing`, and the method and id assertion in `test_handler_exception_returns_32603`; [P3-T2] `test_valid_log_level_env_overrides_level`.
