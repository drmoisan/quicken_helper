# Final QC — Python Static (restart pass)

Timestamp: 2026-12-03T08-03
Command: sh SCRATCH/issue-45-pystatic.sh final2 (env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright)
EXIT_CODE: 0
Output Summary: Black: 174 files would be left unchanged; Ruff: All checks passed!; Pyright: 0 errors, 0 warnings, 0 informations. Identical to the Phase 0 baseline.

- Task: [P3-T2] (loop restarted from [P3-T4])
- Pass type: full
- Restart reason: [P3-T4] self-review FAIL row (Jest `roots`); see `FEATURE/evidence/other/self-review-fix.jest-roots.2026-12-03T08-02.md`.
- Superseded artifact: `final-qc-python-static.2026-12-03T07-59.md`.

| Step | Command | Exit code | Finding count |
|---|---|---|---|
| Format | `poetry run black --check .` | 0 | 0 |
| Lint | `poetry run ruff check --no-fix` | 0 | 0 |
| Type check | `poetry run pyright` | 0 | 0 |
