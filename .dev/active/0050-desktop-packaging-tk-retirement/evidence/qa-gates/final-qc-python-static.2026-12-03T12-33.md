# Final QC: Python Static

Timestamp: 2026-12-03T12-33
Command: sh SCRATCH/issue-50-final-py.sh (static part)
EXIT_CODE: 0
Output Summary: All four static steps exit 0 in one pass; no file rewritten.

| Step | Command | Exit code | Findings |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 ("174 files would be left unchanged.") |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 ("All checks passed!") |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 ("0 errors, 0 warnings, 0 informations") |
| Lock | `env -u VIRTUAL_ENV poetry check --lock` | 0 | 0 errors (one pre-existing advisory warning about `[tool.poetry.dependencies]` without `[project.dependencies]`, also present at BASE) |
