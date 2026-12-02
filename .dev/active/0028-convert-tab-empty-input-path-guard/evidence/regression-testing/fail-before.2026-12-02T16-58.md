# Fail-before run (P1-T1)

Timestamp: 2026-12-02T16-58
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/gui_viewers/test_convert_tab.py
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 17 failed, 5 passed (test selection only, not a gate). Failures are the intended ones: attribute `validate_conversion_paths` missing (10 cases), attribute `_is_existing_file` missing (3 cases), and the unguarded empty input/output reaching the loader instead of the guard message (4 cases). The 5 passing tests are the unchanged existing tests.

Failing tests:
- test_validate_conversion_paths_reports_message (8 cases: empty-input, whitespace-input, missing-input, directory-input, input-reported-before-output, empty-output, whitespace-output, both-valid)
- test_validate_conversion_paths_skips_is_file_for_empty_input (empty, whitespace)
- test_is_existing_file_rejects_directory_and_missing (file, directory, missing)
- test_run_missing_input_shows_error (empty, whitespace)
- test_run_missing_output_shows_error (empty, whitespace)
