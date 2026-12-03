# Task Check — [P2-T2]

Timestamp: 2026-12-03T03-28
Command: sh SCRATCH/issue-40-taskcheck.sh quicken_helper.controllers.task_runner "quicken_helper/controllers/task_runner.py tests/controllers/test_task_runner.py" tests/controllers/test_task_runner.py tests/test_import_side_effects.py
EXIT_CODE: 0
Output Summary: Black 2 files unchanged (exit 0); Ruff `All checks passed!` (exit 0); Pyright `0 errors` (exit 0); pytest 18 passed, 0 failed (exit 0); `quicken_helper/controllers/task_runner.py` 61/61 statements and 8/8 branches covered (100%).

## Changed files

- `tests/controllers/test_task_runner.py` (new; Glob of `tests/**/test_task_runner.py` returned no file before creation)

## Selection and rule

Rule: files under `tests/` matching `task_runner` or `TaskRunner` (Grep result: `tests/controllers/test_task_runner.py` only), plus `tests/test_import_side_effects.py`.
Selection: `tests/controllers/test_task_runner.py`, `tests/test_import_side_effects.py`.

## Fail-before

New API: the tests did not exist before this task; the task check is the evidence (plan [P2-T2]).

## Tests and criteria

| Test | AC |
|---|---|
| `test_submit_returns_succeeded_outcome` | AC-3 |
| `test_raised_error_yields_failed_with_same_object` | AC-4 |
| `test_cancellation_during_run_yields_cancelled` | AC-5 |
| `test_cancel_before_start_never_runs_operation` (ManualExecutor) | AC-6 |
| `test_outcome_on_pending_task_raises_runtime_error` (ManualExecutor), `test_cancel_after_completion_keeps_outcome` | AC-7 |
| `test_operation_returning_after_cancel_without_check_succeeds` (ManualExecutor) | spec `### Task runner` |
| `test_callback_registered_before_completion_runs_once` (ManualExecutor), `test_callback_registered_after_completion_runs_immediately` | AC-8 |
| `test_supplied_token_is_passed_through`, `test_omitted_token_is_new_and_uncancelled` | AC-9 |
| `test_progress_is_passed_to_operation` (supplied reporter and `NULL_PROGRESS`) | spec `### Task runner` |
| `test_shutdown_delegates_to_executor` (records `(True, False)`), `test_thread_pool_factory_builds_thread_pool_executor`, `test_thread_pool_factory_default_constructs_and_shuts_down`, `test_thread_pool_factory_rejects_zero_workers` | AC-10 |

No test calls `submit` on a thread-pool runner.

## Commands and exit codes

| Step | Command | Exit |
|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check <files>` | 0 |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix <files>` | 0 |
| Type check | `env -u VIRTUAL_ENV poetry run pyright <files>` | 0 |
| Tests | `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <selection> --cov=quicken_helper.controllers.task_runner --cov-branch --cov-report=term-missing` | 0 |
