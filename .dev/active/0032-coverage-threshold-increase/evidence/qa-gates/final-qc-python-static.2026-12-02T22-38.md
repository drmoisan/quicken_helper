# Final QC Python Static

Timestamp: 2026-12-02T22-38
Command: sh SCRATCH/issue-32-static.sh (runs the three steps below from the repository root)
EXIT_CODE: 0
Output Summary: Black 0 findings, Ruff 0 findings, Pyright 0 errors; no file rewritten.

| Step | Command | Exit code | Finding count | Output |
|---|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 | `152 files would be left unchanged.` |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 | `All checks passed!` |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 | `0 errors, 0 warnings, 0 informations` |
