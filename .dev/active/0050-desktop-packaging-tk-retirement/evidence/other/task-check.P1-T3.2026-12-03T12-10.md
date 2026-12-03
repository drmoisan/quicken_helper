# Task Check [P1-T3]

Timestamp: 2026-12-03T12-10
Command: black --check, ruff check --no-fix, pyright on the three task files; then env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <selection> --cov=quicken_helper.utilities.csv_profiles --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Output Summary: Black 3 files would be left unchanged; Ruff All checks passed!; Pyright 0 errors; selection 355 passed, 0 failed (both moved tests `test_write_csv_quicken_windows_writes_header_and_rows` and `test_write_csv_quicken_mac_writes_header_and_rows` included); csv_profiles.py 30 statements 0 missed, 4 branches 0 partial (100%). Glob `tests/**/test_csv_profiles.py` returns one path: tests/utilities/test_csv_profiles.py.

## Changed Files

- Created `quicken_helper/utilities/csv_profiles.py`: byte copy of `quicken_helper/gui_viewers/csv_profiles.py` except the first-line path comment (`diff` shows only line 1).
- Moved `tests/gui_viewers/test_csv_profiles.py` to `tests/utilities/test_csv_profiles.py` with `git mv`; import and module docstring now name `quicken_helper.utilities.csv_profiles`; `FakePath` and both tests unchanged.
- Edited `quicken_helper/controllers/io_service.py`: imports `write_csv_quicken_mac` and `write_csv_quicken_windows` from `quicken_helper.utilities.csv_profiles` (import block re-sorted by `ruff check --fix --select I`, I001; static steps re-run clean).
- `tests/controllers/test_io_service.py` and `tests/controllers/test_io_service_errors.py` unchanged.

## Selection

Rule (`### Test Selections`, Python): mirrored test files of the changed production files, every file under `tests/` that a grep finds for `csv_profiles` or `io_service` (test modules only; the non-test helper `tests/sidecar/sidecar_harness.py` is imported by the selected sidecar tests), the moved test file, and `tests/test_import_side_effects.py`.

tests/utilities/test_csv_profiles.py, tests/controllers/test_conversion_pipeline.py, tests/controllers/test_conversion_pipeline_properties.py, tests/controllers/test_conversion_pipeline_run.py, tests/controllers/test_data_session.py, tests/controllers/test_io_service.py, tests/controllers/test_io_service_errors.py, tests/gui_viewers/test_convert_tab.py, tests/gui_viewers/test_convert_tab_pipeline_parity.py, tests/gui_viewers/test_merge_tab_actions.py, tests/sidecar/test_sidecar_context.py, tests/sidecar/test_sidecar_contract.py, tests/sidecar/test_sidecar_dispatcher.py, tests/sidecar/test_sidecar_handlers_session.py, tests/sidecar/test_sidecar_payloads.py, tests/test_import_side_effects.py
