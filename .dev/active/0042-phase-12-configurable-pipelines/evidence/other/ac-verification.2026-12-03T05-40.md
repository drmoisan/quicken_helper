# Acceptance Criteria Verification

Timestamp: 2026-12-03T05-40
Command: review of the evidence artifacts listed per row, against `spec.md` `## Acceptance Criteria`
EXIT_CODE: 0
Output Summary: AC-1 to AC-29 and AC-32 to AC-34 are verified, and each is checked off in `spec.md`. AC-30 (pull request body) and AC-31 (CI on the pull request head) remain unchecked for the orchestrator. Evidence paths are relative to `FEATURE`.

| AC | Status | Evidence |
|---|---|---|
| AC-1 | PASS | `tests/controllers/test_pipeline.py::test_configuration_errors_derive_from_value_error` and `test_pipeline_step_error_is_not_configuration_error`; Pyright strict reports 0 errors (`qa-gates/final-qc-python-static.2026-12-03T05-36.md`); the import lister prints only `stdlib` and `allowed` lines (`qa-gates/scope-check.2026-12-03T05-38.md`). |
| AC-2 | PASS | `test_pipeline_step_rejects_empty_name`, `test_pipeline_rejects_empty_name`, `test_pipeline_copies_steps_at_construction` (`other/task-check.P1-T3.2026-12-03T05-08.md`). |
| AC-3 | PASS | `test_construction_rule_violation`: 11 inputs; rule 1 runs through `build_pipeline` only, and rules 2 to 4 run through both entry points. Each case asserts the type, `step_name`, and the `repr` in the message (`other/task-check.P1-T3.2026-12-03T05-08.md`). |
| AC-4 | PASS | `test_rule_order_unknown_before_duplicate`, `test_rule_order_duplicate_before_missing_sink`, `test_rule_order_missing_before_order`. |
| AC-5 | PASS | `test_step_registry_preserves_input_order`, `test_step_registry_rejects_duplicate_names`. |
| AC-6 | PASS | `test_every_source_sink_placement`: 24 permutations from `itertools.permutations`. |
| AC-7 | PASS | `test_run_applies_every_ordered_selection`: 16 selections; it asserts the left fold and the whole reporter event list (`other/task-check.P1-T4.2026-12-03T05-08.md`). |
| AC-8 | PASS | `test_run_cancelled_before_step_k` (k = 0 to 3), `test_run_cancel_after_last_step_completes`, `test_run_step_raising_cancellation_is_not_wrapped`. |
| AC-9 | PASS | `test_run_wraps_step_error`: `step_name`, the `repr` in the message, and an `is` assertion on `__cause__`. |
| AC-10 | PASS | `test_run_advance_error_is_not_wrapped`, `test_run_finish_error_is_not_wrapped`, `test_run_start_error_runs_nothing`, `test_run_does_not_wrap_base_exception`. |
| AC-11 | PASS | `test_run_forwards_token_identity`, `test_run_passes_none_without_token`, `test_run_twice_returns_equal_results`. |
| AC-12 | PASS | `tests/controllers/test_conversion_pipeline.py`: `test_request_accepts_allowed_value` (13 cases), `test_request_rejects_value_outside_set` (4 cases), `test_request_defaults` (`other/task-check.P2-T2.2026-12-03T05-19.md`). |
| AC-13 | PASS | `test_loader_parses_qfx_and_ofx_suffixes` (`bank.qfx`, `BANK.OFX`), `test_loader_reads_qif_records` (`bank.qif`, `bank.txt`), `test_loader_forwards_encoding_and_token`, `test_loader_parse_error_returns_empty_list_and_stats_error`. |
| AC-14 | PASS | `test_writer_dispatch`: 10 cases, including `explode_splits` with QIF output and with each named profile. |
| AC-15 | PASS | `test_filter_date_range_step_matches_helper`, `test_filter_payees_step_matches_helper` (options present and empty; deep-copy comparison), `test_filter_steps_pass_request_options_unchanged`. These tests are in `tests/controllers/test_conversion_pipeline_run.py` under the recorded test-file contingency (`other/deviation-conversion-tests.2026-12-03T05-28.md`, `other/task-check.P2-T3.2026-12-03T05-28.md`). |
| AC-16 | PASS | `test_default_pipeline_shape`, `test_reordered_filters_produce_same_records` (same contingency file). |
| AC-17 | PASS | `test_load_step_forwards_request_fields_and_stores_result`, `test_write_step_forwards_records_and_request`, `test_run_returns_filtered_records_and_stats`, `test_run_continues_after_parse_errors`, `test_run_uses_supplied_pipeline`, `test_run_without_pipeline_uses_default_loader_and_writer`. |
| AC-18 | PASS | `test_load_cancellation_propagates_from_parser`: default loader, a stream whose `read` cancels the token, an unwrapped `OperationCancelledError`, no writer call, and reporter events exactly `start` then `finish`. |
| AC-19 | PASS | `test_task_runner_succeeds`, `test_task_runner_cancelled_before_run`, `test_task_runner_failed_writer_reports_step_error` (`TaskRunner(InlineExecutor())`). |
| AC-20 | PASS | All 11 matrix node IDs pass and all 4 negative controls pass (`qa-gates/parity-node-ids.2026-12-03T05-34.md`, `regression-testing/parity-discrimination.2026-12-03T05-34.md`). |
| AC-21 | PASS | `qa-gates/headless-helper-control.2026-12-03T05-31.md`: the diff adds members only; pass-before and pass-after both have 58 passes for the three modules, which are unedited. |
| AC-22 | PASS | `qa-gates/self-review.2026-12-03T05-40.md`, "Required Specific Rows": module docstring statements, the `Pipeline.run` docstring, 0 definitions without a docstring, and intent and decision comments. |
| AC-23 | PASS | The determinism Grep has 0 matches, and the only `.submit(` call is on an `InlineExecutor` runner (`qa-gates/scope-check.2026-12-03T05-38.md`). All file reads and writes go through monkeypatched seams (self-review section 1). |
| AC-24 | PASS | The module-level statements build nothing (`qa-gates/scope-check.2026-12-03T05-38.md`); `tests/test_import_side_effects.py` passes in the final run (`qa-gates/final-qc-pytest.2026-12-03T05-37.md`). |
| AC-25 | PASS | `qa-gates/scope-check.2026-12-03T05-38.md`: two new production files, no existing `quicken_helper/` file modified, the never-edited diff is empty, the `pyproject.toml`, `poetry.lock`, and `.gitignore` changes are as specified, and there are 0 suppression tokens. |
| AC-26 | PASS | `pipeline.py` and `conversion_pipeline.py` each have 100% line and 100% branch coverage (`qa-gates/coverage-per-file.2026-12-03T05-38.md`). |
| AC-27 | PASS | Totals are 95.36% line (Phase 0: 94.51%) and 92.85% branch (Phase 0: 91.58%); no file lost coverage (`qa-gates/coverage-per-file.2026-12-03T05-38.md`). |
| AC-28 | PASS | Black, Ruff, and Pyright are clean in one pass (`qa-gates/final-qc-python-static.2026-12-03T05-36.md`); the full suite through the launcher exits 0 with 1177 passed (`qa-gates/final-qc-pytest.2026-12-03T05-37.md`). |
| AC-29 | PASS | Every new file is under 500 lines (the largest has 499), and `headless_tk.py` has 327 lines (`qa-gates/scope-check.2026-12-03T05-38.md`). |
| AC-30 | Not evaluated (orchestrator) | The statements are prepared in `other/follow-ups.2026-12-03T05-39.md`, `## Pull Request Statements`. |
| AC-31 | Not evaluated (orchestrator) | CI-dependent; it is checked at the CI green gate. |
| AC-32 | PASS | The `pyproject.toml` diff is one `hypothesis` line; the lock comparer reports `ADDED` only (`hypothesis 6.170.27`, `sortedcontainers 2.4.0`); `poetry check --lock` exits 0 (`qa-gates/scope-check.2026-12-03T05-38.md`, `qa-gates/dependency-check.2026-12-03T04-56.md`); owner authorization is recorded in `other/owner-authorization-hypothesis.2026-12-03T04-29.md`. |
| AC-33 | PASS | 9 property tests, each with its property stated in the docstring, pass in the final run (node IDs in `qa-gates/final-qc-pytest.2026-12-03T05-37.md`); the docstring review is in `qa-gates/self-review.2026-12-03T05-40.md`. |
| AC-34 | PASS | Settings and `@given` counts are 5 and 5, and 4 and 4; the storage Grep has 0 matches; the `.gitignore` entry is `/.hypothesis/` (line 22); `git status --porcelain` after the final run lists no `.hypothesis` path (`qa-gates/scope-check.2026-12-03T05-38.md`, `qa-gates/final-qc-pytest.2026-12-03T05-37.md`). |
