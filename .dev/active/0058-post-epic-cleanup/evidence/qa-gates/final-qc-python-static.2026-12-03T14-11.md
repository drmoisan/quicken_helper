# Final QC Python Static

Timestamp: 2026-12-03T14-11
Command: env -u VIRTUAL_ENV poetry run black --check .; env -u VIRTUAL_ENV poetry run ruff check --no-fix; env -u VIRTUAL_ENV poetry run pyright
EXIT_CODE: 0
Output Summary: First pass clean; no file rewritten. Black: 180 files would be left unchanged (0 findings); Ruff: All checks passed! (0 findings); Pyright: 0 errors, 0 warnings, 0 informations (0 findings).

| Step | Command | EXIT_CODE | Finding count |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 |
