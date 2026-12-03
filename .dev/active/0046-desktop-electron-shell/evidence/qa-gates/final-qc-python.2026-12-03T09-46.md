# Final QC Python

Timestamp: 2026-12-03T09-46
Command: env -u VIRTUAL_ENV poetry install --no-interaction; env -u VIRTUAL_ENV poetry run black --check .; env -u VIRTUAL_ENV poetry run ruff check --no-fix; env -u VIRTUAL_ENV poetry run pyright; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest
EXIT_CODE: 0
Pass type: full
Tier: CURRENT
Output Summary: Regression check of the Python toolchain on the final tree. The branch changes no Python file, `pyproject.toml`, or `poetry.lock`. The worktree `.venv` was incomplete (no `pytest-xdist`, `pandas-stubs`, or the locked `black`, `ruff`, and `pyright`), so a first attempt with that environment failed for environmental reasons on files this branch does not touch; `poetry install` from the unchanged lock file installed 44 packages, and `poetry.lock` is unchanged.

| Step | Command | Exit code | Result |
|---|---|---|---|
| Format | `poetry run black --check .` | 0 | PASS, 194 files unchanged |
| Lint | `poetry run ruff check --no-fix` | 0 | PASS, all checks passed |
| Type check | `poetry run pyright` | 0 | PASS, 0 errors, 0 warnings |
| Test | launcher `pytest` (`poetry run pytest -n auto`, integration and golden lanes excluded) | 0 | PASS, 1465 passed in 11.46 s, 0 failed |
