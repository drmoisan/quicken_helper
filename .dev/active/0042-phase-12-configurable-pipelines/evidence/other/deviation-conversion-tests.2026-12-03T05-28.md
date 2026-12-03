# Deviation: Conversion Run Tests in a Second File

Timestamp: 2026-12-03T05-28
Command: wc -l tests/controllers/test_conversion_pipeline.py (305 lines after [P2-T2]); Glob `tests/**/test_conversion_pipeline_run.py` (no match before creation); wc -l tests/controllers/test_conversion_pipeline_run.py (498 lines)
EXIT_CODE: 0
Output Summary: the test-file contingency of the plan's `## Execution Terms` applies. The [P2-T3] tests (17 test functions and their helpers, about 500 lines) added to the 305 lines of `tests/controllers/test_conversion_pipeline.py` would have taken that file past 500 logical lines, so they are in the new file `tests/controllers/test_conversion_pipeline_run.py` with the same test names and assertions.

- Trigger: `test_conversion_pipeline.py` would reach 500 logical lines (305 existing plus the [P2-T3] tests).
- New file: `tests/controllers/test_conversion_pipeline_run.py` (unique basename; 498 lines). It defines its own `RecordingReporter` with optional hooks (a mapping from hook point to a callable run after recording, such as `token.cancel` or a function that raises), as the code and test rules of the plan require for each new unit-test file.
- Tests moved: `test_filter_date_range_step_matches_helper`, `test_filter_payees_step_matches_helper`, `test_filter_steps_pass_request_options_unchanged`, `test_default_pipeline_shape`, `test_reordered_filters_produce_same_records`, `test_load_step_forwards_request_fields_and_stores_result`, `test_write_step_forwards_records_and_request`, `test_run_returns_filtered_records_and_stats`, `test_run_continues_after_parse_errors`, `test_run_uses_supplied_pipeline`, `test_run_without_pipeline_uses_default_loader_and_writer`, `test_load_cancellation_propagates_from_parser`, `test_task_runner_succeeds`, `test_task_runner_cancelled_before_run`, `test_task_runner_failed_writer_reports_step_error`.
- Consequences under the plan: the [P2-T5] and [P3-T3] gate unions include `tests/controllers/test_conversion_pipeline_run.py`; the [P4-T4] scope check expects six new test files and greps seven new or modified test files.
- Production contingency: not applied. `quicken_helper/controllers/conversion_pipeline.py` has 395 lines, below the 450-line threshold, so `conversion_io.py` is not created.
