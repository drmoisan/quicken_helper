Timestamp: 2026-12-03T07-53
Command: sh SCRATCH/issue-47-taskcheck.sh quicken_helper.sidecar.tasks,quicken_helper.sidecar.context "quicken_helper/sidecar/tasks.py quicken_helper/sidecar/context.py tests/sidecar/test_sidecar_tasks.py tests/sidecar/test_sidecar_context.py" tests/sidecar/test_sidecar_framing.py tests/sidecar/test_sidecar_payloads.py tests/sidecar/test_sidecar_tasks.py tests/sidecar/test_sidecar_context.py tests/test_import_side_effects.py
EXIT_CODE: 0
Output Summary:
- Changed files (new): quicken_helper/sidecar/tasks.py, quicken_helper/sidecar/context.py, tests/sidecar/test_sidecar_tasks.py, tests/sidecar/test_sidecar_context.py.
- Selection rule: files under tests/ matching the sidecar token `quicken_helper.sidecar`, plus the created test files, plus tests/test_import_side_effects.py.
- Black check exit 0; Ruff --no-fix exit 0; Pyright exit 0 (0 errors).
- Pytest selection: 140 passed, 0 failed; exit 0. Named tests present: test_task_ids_increment_from_one, test_finished_follows_progress_and_clears_busy_first, test_progress_fraction_known_total, test_progress_fraction_unknown_total_is_null, test_progress_fraction_clamped_to_one, test_progress_emits_only_on_percentage_change, test_cancel_unknown_task_returns_32005, test_cancel_finished_task_returns_32005, test_cancel_pending_task_finishes_cancelled (QueuedExecutor), test_cancel_inside_inline_operation_finishes_cancelled, test_outcome_error_mapping (8 SD8 rows), test_default_services_forward_to_controllers (10 defaults), test_successful_load_drops_match_sessions.
- Informational coverage: quicken_helper/sidecar/tasks.py 129/129 statements, 30/30 branches; quicken_helper/sidecar/context.py 76/76 statements, 8/8 branches; no missing line.
