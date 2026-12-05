# Final QC — Python Static (restart pass)

Timestamp: 2026-12-05T05-18
Command: sh SCRATCH/issue-64-static-r1.sh (Python steps below)
EXIT_CODE: 0
Output Summary: Black `279 files would be left unchanged.`; Ruff `All checks passed!`; Pyright `0 errors, 0 warnings, 0 informations`. Zero findings. Restart reason: the [P6-T4] file-size split recorded in `evidence/other/final-qa-restart.2026-12-05T05-18.md`.

| Step | Command | EXIT_CODE | Findings |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 (279 files would be left unchanged) |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 (All checks passed!) |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors |

No step rewrote a file.
