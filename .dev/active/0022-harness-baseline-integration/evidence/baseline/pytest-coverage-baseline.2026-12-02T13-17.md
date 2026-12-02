# Pytest Coverage Baseline (Phase 0 baseline) - FAILED RUN, STOP CONDITION

Timestamp: 2026-12-02T13-17
Task: [P0-T5]
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing
EXIT_CODE: 1
Output Summary:
- Status: FAILED. Stop condition `Parallel-only failures` of the plan applies; [P0-T5] is not checked off and this run is not a valid `Phase 0 baseline`.
- Session: pytest 8.4.2, Python 3.13.17, configfile `pyproject.toml`, plugins cov-7.0.0 and xdist-3.8.0, 24 workers, 385 items collected by the workers.
- Result line: `369 passed, 88 errors in 7.92s`. Failed: 0. Skipped: 0. Errors: 88.
- Root cause recorded in every error: `ValueError: Unable to configure handler 'file'`, caused by `FileNotFoundError` for `logs/app.log` under the repository root. The `logs/` directory does not exist on this host (`/logs/` is ignored by `.gitignore`). The handler path `logs/app.log` is defined in `quicken_helper/utilities/config_logging.py` (`LOGGING`), and `logging.config.dictConfig(LOGGING)` runs at import time in `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`.
- Collection errors (each reported once per worker, 24 x 3 = 72): `tests/controllers/test_category_match_session.py`, `tests/controllers/test_match_excel.py`, `tests/controllers/test_qif_loader_protocol.py`.
- Setup errors (16): `tests/gui_viewers/test_app.py::test_app_init_builds_tabs`; `tests/gui_viewers/test_convert_tab.py::test_parse_payee_filters_parses_lines_and_commas`, `::test_run_decline_overwrite_does_not_write`, `::test_run_missing_input_shows_error`, `::test_run_missing_output_shows_error`, `::test_run_writes_csv_windows_profile`, `::test_update_output_extension_blank_out_uses_in_path`, `::test_update_output_extension_switches_extension`; `tests/gui_viewers/test_merge_tab.py::test_browse_out_sets_out_path`, `::test_browse_qif_sets_in_and_suggests_out`, `::test_export_listbox_writes_file`, `::test_init_builds_widgets_and_state`, `::test_load_and_auto_populates_lists_on_success`, `::test_load_and_auto_validates_missing_inputs`, `::test_manual_match_requires_selection_and_calls_session`, `::test_manual_unmatch_from_pairs_calls_session`.
- Reports: `artifacts/python/coverage.json` and `artifacts/python/lcov.info` were written (stop condition `Missing reports` does not apply).
- Coverage of this incomplete run (informational only, not a baseline; read with `SCRATCH/issue-22-coverage-summary.py`): lines 1938/4338 = 44.67%; branches 452/1346 = 33.58%. Modules imported only by the erroring test files are under-measured in this run.
- Assessment: the failure is caused by a missing host directory, not by parallel execution as such; the plan's stop condition covers any failing or erroring test. No worker count, test file, or production file was changed.
