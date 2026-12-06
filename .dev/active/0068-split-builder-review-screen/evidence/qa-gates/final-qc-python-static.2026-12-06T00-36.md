# Final QC — Python static (confirmation pass)

Timestamp: 2026-12-06T00-30
Command: env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright
EXIT_CODE: 0
Head: 35b390bfbc205d660d0106602bd7f26aea14335e
Output Summary:
- Environment: `env -u VIRTUAL_ENV poetry install` completed in this worktree before the run.
- `env -u VIRTUAL_ENV poetry run black --check .` — EXIT_CODE 0; findings 0; `397 files would be left unchanged.`
- `env -u VIRTUAL_ENV poetry run ruff check --no-fix` — EXIT_CODE 0; findings 0; `All checks passed!`
- `env -u VIRTUAL_ENV poetry run pyright` — EXIT_CODE 0; findings 0; `0 errors, 0 warnings, 0 informations`.
- No tracked file was rewritten (`git status --porcelain` lists no tracked change after the run).
