# Final QC: Python static steps ([P6-T1], pass 3)

Timestamp: 2026-12-06T00-02
Command: SCRATCH/issue-69-final-static.sh py (runs, from the worktree root: env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright ; env -u VIRTUAL_ENV poetry check --lock)
EXIT_CODE: 0
Output Summary:
- Merged head 3eb3a20 plus the Phase 6 working-tree changes listed under Restart history. BASE = merge base of origin/epic/all-in-one-helper-integration and HEAD (31e0ea0).
- All four steps exited 0 in one pass after the last file change. This artifact supersedes `final-qc-python-static.2026-12-05T23-57.md`.

| Step | Command | EXIT_CODE | Findings |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 (`408 files would be left unchanged.`) |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 (`All checks passed!`) |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 (`0 errors, 0 warnings, 0 informations`) |
| Lock check | `env -u VIRTUAL_ENV poetry check --lock` | 0 | 0 errors; one Poetry warning that `[tool.poetry.dependencies]` is set without `[project.dependencies]` (pre-existing configuration, also present at the Phase 0 baseline) |

## Restart history

- Pass 1 (2026-12-05T23-52): every step exited 0; repo-wide branch coverage 98.40% against the Phase 0 baseline 98.44%, caused by this feature's new files (files present at Phase 0 unchanged at 99.59%/98.44%; sibling issue 66 files 100%/100%; this feature's added files 99.69%/96.43%). Fix: two tests for uncovered defensive paths (`test_receipt_without_total_line_reports_null_stated_total`, `test_kind_sum_rejects_money_line_without_amount`).
- Pass 2 (2026-12-05T23-56): all steps exited 0, repo-wide 99.68%/98.48%. The [P6-T3] size check then found `quicken_helper/orders/adapters/strict_readers.py` at 530 logical lines, above the plan's limit of 500 for a new production module. Fix: `UnknownShapeError`, `json_type_name`, `key_path`, `index_path`, `ROOT_PATH`, and `MISSING` moved unchanged to the new module `quicken_helper/orders/adapters/shape_errors.py` (105 logical lines) and re-exported by `strict_readers` (now 459 logical lines), so no importer changed; new test file `tests/orders/adapters/test_shape_errors.py` (four tests, eleven cases). The loop restarted at format for both languages.
- Pass 3: this artifact and `final-qc-pytest.2026-12-06T00-05.md`.
