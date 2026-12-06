# Final QC: Python static steps ([P6-T1])

Timestamp: 2026-12-05T23-56
Command: SCRATCH/issue-69-final-static.sh py (runs, from the worktree root: env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright ; env -u VIRTUAL_ENV poetry check --lock)
EXIT_CODE: 0
Output Summary:
- Merged head: 3eb3a20 plus the two test additions of this loop (see Restart history). BASE = merge base of origin/epic/all-in-one-helper-integration and HEAD (31e0ea0).
- All four steps exited 0 in one pass after the last file change.

| Step | Command | EXIT_CODE | Findings |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 (`406 files would be left unchanged.`) |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 (`All checks passed!`) |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 (`0 errors, 0 warnings, 0 informations`) |
| Lock check | `env -u VIRTUAL_ENV poetry check --lock` | 0 | 0 errors; one Poetry warning that `[tool.poetry.dependencies]` is set without `[project.dependencies]` (pre-existing configuration, also present at the Phase 0 baseline) |

## Restart history

- Pass 1 (static 2026-12-05T23-52, pytest 2026-12-05T23-53): every step exited 0, but the repo-wide branch coverage was 98.40% against the Phase 0 baseline 98.44%. Attribution: files present at Phase 0 were unchanged (line 99.59%, branch 98.44%); the merged sibling files (issue 66 categorization, 19 files) were at 100%/100%; this feature's 27 added Python files were at line 99.69%, branch 96.43%, so the drop came from this feature's new files. Fix: two tests added for uncovered defensive paths of this feature (`test_receipt_without_total_line_reports_null_stated_total` in `tests/orders/adapters/receipts/test_receipt_adapter.py`; `test_kind_sum_rejects_money_line_without_amount` in `tests/orders/adapters/receipts/test_receipt_reconcile.py`). No production file changed. The loop restarted at format.
- Pass 2: this artifact (static) and `final-qc-pytest` of the same pass.
