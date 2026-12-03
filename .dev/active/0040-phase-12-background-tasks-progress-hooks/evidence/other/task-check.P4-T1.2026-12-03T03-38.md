# Task Check — [P4-T1]

Timestamp: 2026-12-03T03-38
Command: sh SCRATCH/issue-40-taskcheck.sh quicken_helper.controllers.match_excel "quicken_helper/controllers/match_excel.py tests/controllers/test_match_excel_progress.py" <selection>
EXIT_CODE: 0
Output Summary: Black 2 files unchanged (exit 0); Ruff `All checks passed!` (exit 0); Pyright `0 errors` (exit 0); pytest 63 passed, 0 failed (exit 0). `match_excel.py` 165/167 lines and 54/56 branches; the misses (lines 469-470 in `_txn_amount`, branches 68->72 and 70->69 in `_normalize_split_sequence`) are the Phase 0 misses at shifted positions. `match_excel.py` has 553 lines and the new test file 320 (`wc -l`).

## Changed files

- `quicken_helper/controllers/match_excel.py`: `load_excel_rows` gains keyword-only `progress` and `cancellation`; `check_cancelled` before `read_excel_df` and after it returns; the missing-columns check keeps its place; the row loop uses the hook shape with `total=len(df)`; `except OperationCancelledError: raise` precedes `except Exception`, so cancellation is not logged. Docstring, loop intent comment, comprehension comment, and branch decision comment added.
- `tests/controllers/test_match_excel_progress.py` (new; Glob returned no file before creation)

## Fail-before

The new tests fail before the change with `TypeError` (unexpected keyword argument `progress`); new API, so the task check is the evidence (plan [P4-T1]).

## Selection and rule

Rule: files under `tests/` matching `match_excel` or `load_excel_rows`, the created test file, and `tests/test_import_side_effects.py`.
Selection: `tests/controllers/test_match_excel_progress.py`, `tests/controllers/test_data_session.py`, `tests/gui_viewers/test_category_popout.py`, `tests/controllers/test_match_excel_workflows.py`, `tests/gui_viewers/test_merge_tab.py`, `tests/controllers/test_match_excel.py`, `tests/test_import_side_effects.py`.

Existing-test dispositions: `tests/controllers/test_match_excel.py` and `tests/controllers/test_match_excel_workflows.py` (reader doubles called with the unchanged `(path, sheet_name=0)` shape) pass unchanged; `tests/gui_viewers/test_merge_tab_actions.py` does not reference the changed symbols and is unchanged.

## Tests and criteria

| Test | AC |
|---|---|
| `test_load_excel_rows_reports_each_row[0]`, `[3]` | AC-14 |
| `test_load_excel_rows_result_equals_unhooked_call` | spec `### Hook parameters` |
| `test_cancel_before_read_skips_read_and_start` (reader never called, empty event list, no ERROR record) | AC-14 |
| `test_cancel_during_read_raises_before_start` (empty event list, no ERROR record) | AC-14 |
| `test_missing_columns_raises_without_reporter_call` (empty event list) | spec `### Progress reporter contract` |
| `test_cancel_after_k_rows_raises_and_finishes_once` (no ERROR record) | AC-14 |
| `test_reporter_error_is_logged_and_reraised` (one ERROR record, one finish) | AC-18 (Excel) |
