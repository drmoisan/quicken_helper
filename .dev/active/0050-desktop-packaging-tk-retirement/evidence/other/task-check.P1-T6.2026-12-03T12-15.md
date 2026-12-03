# Task Check [P1-T6]

Timestamp: 2026-12-03T12-15
Command: black, ruff check --no-fix, pyright on the two task files; then env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar/test_sidecar_main.py tests/test_import_side_effects.py --cov=quicken_helper.sidecar.__main__ --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Output Summary: Black 2 files left unchanged; Ruff All checks passed!; Pyright 0 errors; selection 14 passed, 0 failed (including `test_main_configures_logging_before_serving` and `tests/test_import_side_effects.py`); `quicken_helper/sidecar/__main__.py` 59 statements 0 missed, 10 branches 0 partial (100%; Phase 0 was 100% line and 100% branch, so no previously covered line is missing). A grep of the file finds no `from .` import; `main()` stays behind `if __name__ == "__main__"`. No `logs` directory was created by the run.

## Changed Files

- `quicken_helper/sidecar/__main__.py` (DPK-8 (a) only): imports `configure_logging` from `quicken_helper.utilities.config_logging` and calls `configure_logging()` inside `main()` before the task runner, dispatcher, and `serve`; module and `main` docstrings updated. DPK-8 (b): no relative import existed, so none was converted. DPK-8 (c): the `__main__` guard is unchanged.
- `tests/sidecar/test_sidecar_main.py`: added `ConfigureLoggingRecorder` and the autouse fixture `replace_configure_logging`, which replaces `configure_logging` on the entry module and on `quicken_helper.utilities.config_logging` (the latter covers `test_module_entry_point_runs_main`, whose `runpy` run re-imports the entry module), so every existing test that calls `main()` runs with a recorder and writes no log file; added `test_main_configures_logging_before_serving`, which replaces `serve` with a recorder and asserts the event order `["configure_logging", "serve"]`. Other tests unchanged.

## Observation

`build_logging_config` adds a root console handler on standard error. With the sidecar package handler that `main` adds, a `quicken_helper.sidecar` record can reach standard error twice in production. Both writes go to standard error, which D1 permits for logs; the protocol stream is unaffected. DPK-8 permits only the added call, so no further change is made.

## Selection

Rule (`### Test Selections`, Python): the sidecar entry test file (the only file under `tests/` that names `quicken_helper.sidecar.__main__` / `sidecar import __main__`) and `tests/test_import_side_effects.py`.
