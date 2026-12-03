# Phase Gate P3

Timestamp: 2026-12-03T05-35
Command: sh SCRATCH/issue-42-phasegate.sh tests/gui_viewers/test_convert_tab_pipeline_parity.py tests/gui_viewers/test_merge_tab_actions.py tests/gui_viewers/test_merge_tab_previews.py tests/gui_viewers/test_probe_tab.py tests/controllers/test_conversion_pipeline.py tests/controllers/test_conversion_pipeline_properties.py tests/test_import_side_effects.py tests/controllers/test_conversion_pipeline_run.py (black --check .; ruff check --no-fix; pyright; run-test-suite.sh pytest <union>; git status --porcelain)
EXIT_CODE: 0
Output Summary: one clean pass. Black "174 files would be left unchanged." (exit 0); Ruff "All checks passed!" (exit 0); Pyright "0 errors, 0 warnings, 0 informations" (exit 0); unit stage 129 passed, 0 failed (exit 0); `git status --porcelain` after the unit stage lists 0 paths starting with `.hypothesis`.

- Union (8 files):
  - `tests/controllers/test_conversion_pipeline.py`
  - `tests/controllers/test_conversion_pipeline_properties.py`
  - `tests/controllers/test_conversion_pipeline_run.py`
  - `tests/gui_viewers/test_convert_tab_pipeline_parity.py`
  - `tests/gui_viewers/test_merge_tab_actions.py`
  - `tests/gui_viewers/test_merge_tab_previews.py`
  - `tests/gui_viewers/test_probe_tab.py`
  - `tests/test_import_side_effects.py`
- Union rule: the union of the task selections of [P3-T1] and [P3-T2] under `### Test Selections` (helper token `headless_tk`, conversion token `conversion_pipeline`, the files the tasks create or edit, plus `tests/test_import_side_effects.py`). `test_conversion_pipeline_run.py` is included because the test-file contingency applies.
- Stages 4 and 6 (architecture-boundary and contract checks): the repository defines none.
- The phase gate measures no coverage.
