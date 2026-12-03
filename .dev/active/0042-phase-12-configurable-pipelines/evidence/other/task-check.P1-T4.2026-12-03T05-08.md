# Task Check [P1-T4]

Timestamp: 2026-12-03T05-08
Command: sh SCRATCH/issue-42-taskcheck.sh quicken_helper.controllers.pipeline "quicken_helper/controllers/pipeline.py tests/controllers/test_pipeline.py" tests/controllers/test_pipeline.py tests/test_import_side_effects.py
EXIT_CODE: 0
Output Summary: Black, Ruff `--no-fix`, Pyright exit 0; launcher pytest 89 passed, exit 0; `--cov=quicken_helper.controllers.pipeline`: 95 statements, 0 missing, 26 branches, 0 partial (100%); 0 `.hypothesis` lines in `git status --porcelain`; `tests/controllers/test_pipeline.py` has 499 lines.

- Changed files: `tests/controllers/test_pipeline.py` (run tests appended; helpers compacted so that the file stays below 500 lines).
- Selection rule: Grep of `tests/` for `quicken_helper.controllers.pipeline`, plus `tests/test_import_side_effects.py`.
- Coverage table line: `quicken_helper\controllers\pipeline.py 95 0 26 0 100%`.
- Tests (AC-7 to AC-11): `test_run_applies_every_ordered_selection` (16 selections; pipeline name `selection-run` distinct from the step names; registry inserted sink-first, so its order differs from each run order; left fold computed with `functools.reduce`), `test_run_cancelled_before_step_k` (k = 0 to 3), `test_run_cancel_after_last_step_completes`, `test_run_step_raising_cancellation_is_not_wrapped`, `test_run_wraps_step_error`, `test_run_advance_error_is_not_wrapped`, `test_run_finish_error_is_not_wrapped`, `test_run_start_error_runs_nothing`, `test_run_does_not_wrap_base_exception`, `test_run_forwards_token_identity`, `test_run_passes_none_without_token`, `test_run_twice_returns_equal_results`. Each reporter test asserts the whole event list.
