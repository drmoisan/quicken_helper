# Final QC — Python Static Stages

Timestamp: 2026-12-03T03-44
Command: sh SCRATCH/issue-40-static.sh (env -u VIRTUAL_ENV poetry run black --check .; env -u VIRTUAL_ENV poetry run ruff check --no-fix; env -u VIRTUAL_ENV poetry run pyright)
EXIT_CODE: 0
Output Summary: one clean pass of the three static stages; no stage failed or rewrote a file. Black `166 files would be left unchanged` (0 files to reformat); Ruff `All checks passed!` (0 findings); Pyright `0 errors, 0 warnings, 0 informations`.

| Step | Command | Exit | Findings |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 files would be reformatted (166 unchanged) |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 (All checks passed!) |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors, 0 warnings |

Compared with the Phase 0 baselines (`evidence/baseline/black-baseline.2026-12-03T03-21.md`, `ruff-baseline.2026-12-03T03-21.md`, `pyright-baseline.2026-12-03T03-21.md`): all three remain clean; the file count rose from 158 to 166 with the eight new files.
