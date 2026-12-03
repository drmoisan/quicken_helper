Timestamp: 2026-12-03T08-24
Command: sh SCRATCH/issue-47-static.sh lock
EXIT_CODE: 0
Output Summary:
Restart reason: the [P4-T3] logical line count found two new test files above 500 lines (tests/sidecar/test_sidecar_dispatcher.py 547, tests/sidecar/test_sidecar_handlers_session.py 575). The shared fakes of those files and of tests/sidecar/test_sidecar_contract.py (`DispatchHarness`, `make_dispatch_harness`, `qif_loader_returning`, `bank_rows`, `excel_loader`, `SaveRecorder`, `D3_METHODS`, `QIF_TEXT`) moved into tests/sidecar/sidecar_harness.py; no test was removed. Ruff `--fix --select F401,I` removed the imports this left unused and re-sorted the import blocks of the edited test files. The final QA loop restarted at [P4-T1].

| Step | Command | Exit code | Findings |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 files would be reformatted ("194 files would be left unchanged") |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 ("All checks passed!") |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 ("0 errors, 0 warnings, 0 informations") |
| Lock | `env -u VIRTUAL_ENV poetry check --lock` | 0 | 0 errors; the informational Poetry warning about `[tool.poetry.dependencies]` without `[project.dependencies]` (existing `pyproject.toml` layout) |
- One clean pass.
- AC: spec S22 (lock check part), S24.
