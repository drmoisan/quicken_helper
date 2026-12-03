Timestamp: 2026-12-03T08-11
Command: sh SCRATCH/issue-47-taskcheck.sh quicken_helper.sidecar.__main__ "quicken_helper/sidecar/__main__.py tests/sidecar/test_sidecar_main.py" tests/sidecar/test_sidecar_framing.py tests/sidecar/test_sidecar_payloads.py tests/sidecar/test_sidecar_tasks.py tests/sidecar/test_sidecar_context.py tests/sidecar/test_sidecar_handlers_session.py tests/sidecar/test_sidecar_handlers_match.py tests/sidecar/test_sidecar_dispatcher.py tests/sidecar/test_sidecar_main.py tests/test_import_side_effects.py
EXIT_CODE: 0
Output Summary:
- Changed files (new): quicken_helper/sidecar/__main__.py, tests/sidecar/test_sidecar_main.py.
- Selection rule: files under tests/ matching the sidecar token `quicken_helper.sidecar`, plus the created test file, plus tests/test_import_side_effects.py (which executes the `__main__.py` module body; the `__name__` guard does not run there).
- Black check exit 0; Ruff --no-fix exit 0; Pyright exit 0 (0 errors).
- Pytest selection: 226 passed, 0 failed; exit 0. Named tests present: test_in_memory_session_handshake_load_shutdown (real DataSession, patched qif_loader.open_for_read, exit 0), test_end_of_input_returns_zero_and_finishes_running_task, test_shutdown_cancels_running_task_before_exit, test_print_during_handling_reaches_stderr, test_logs_reach_stderr_only, test_invalid_log_level_falls_back_to_info, test_valid_log_level_env_overrides_level (DEBUG and unset), test_main_restores_stdout_and_removes_handler (handlers and prior level restored), test_sidecar_modules_import_no_network_or_gui_module, test_module_entry_point_runs_main (runpy with patched process streams; SystemExit code 0).
- Informational coverage: quicken_helper/sidecar/__main__.py 57/57 statements, 10/10 branches; no missing line.
- First run of this check failed four tests and two Pyright findings: `sys.stderr` was patched in an autouse fixture, and pytest's capture resets `sys.stderr` between setup and call; the patch moved into the test bodies (`capture_stderr`), and an untyped lambda was replaced by a typed function. The run above is the clean re-run.
- AC checked: spec S18, S19, S20; user story U1.
