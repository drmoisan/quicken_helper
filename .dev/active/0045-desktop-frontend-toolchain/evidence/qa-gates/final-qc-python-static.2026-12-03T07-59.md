# Final QC — Python Static

Timestamp: 2026-12-03T07-58
Command: sh SCRATCH/issue-45-pystatic.sh final (env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright)
EXIT_CODE: 0
Output Summary: Black: 174 files would be left unchanged; Ruff: All checks passed!; Pyright: 0 errors, 0 warnings, 0 informations. Each finding count (0) equals the [P0-T1] baseline.

- Task: [P3-T2]
- Pass type: full
- Tier: CURRENT
- Restart reason: none

| Step | Command | Exit code | Finding count | [P0-T1] baseline |
|---|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 | 0 |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 | 0 |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 | 0 |
