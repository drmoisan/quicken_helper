# Final QC: Python static steps ([P6-T1], pass 4)

Timestamp: 2026-12-06T00-16
Command: SCRATCH/issue-69-final-static.sh py (runs, from the worktree root: env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright ; env -u VIRTUAL_ENV poetry check --lock)
EXIT_CODE: 0
Output Summary:
- Merged head 3eb3a20 plus every Phase 6 working-tree change (restart history below). BASE = 31e0ea0 (merge base of origin/epic/all-in-one-helper-integration and HEAD).
- All four steps exited 0 in one pass after the last file change. Supersedes `final-qc-python-static.2026-12-06T00-05.md` and `final-qc-python-static.2026-12-05T23-57.md`.

| Step | Command | EXIT_CODE | Findings |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 (`409 files would be left unchanged.`) |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 (`All checks passed!`) |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 (`0 errors, 0 warnings, 0 informations`) |
| Lock check | `env -u VIRTUAL_ENV poetry check --lock` | 0 | 0 errors; one Poetry warning that `[tool.poetry.dependencies]` is set without `[project.dependencies]` (pre-existing configuration, also present at the Phase 0 baseline) |

## Restart history

- Pass 1 (2026-12-05T23-52): all steps exit 0; repo-wide branch coverage 98.40% below the Phase 0 baseline 98.44%, caused by this feature's new files. Fix: `test_receipt_without_total_line_reports_null_stated_total` (`tests/orders/adapters/receipts/test_receipt_adapter.py`) and `test_kind_sum_rejects_money_line_without_amount` (`tests/orders/adapters/receipts/test_receipt_reconcile.py`).
- Pass 2 (2026-12-05T23-56): all steps exit 0, coverage 99.68%/98.48%. The [P6-T3] size check found `quicken_helper/orders/adapters/strict_readers.py` at 530 logical lines (limit 500 for a new production module). Fix: the error class and key-path helpers moved unchanged to `quicken_helper/orders/adapters/shape_errors.py` (105 lines), re-exported by `strict_readers` (459 lines); new test file `tests/orders/adapters/test_shape_errors.py`.
- Pass 3 (2026-12-06T00-02): all steps exit 0. The [P6-T6] acceptance-criteria audit found four criteria whose storage path had no named test (S-ADP-13 "are stored" for both retailers, S-RCP-22 "is stored" for the non-story receipts, U-F7-2 and U-F7-3 at the import level). Fix, tests only: new `tests/sidecar/test_sidecar_handlers_order_sync_fees.py` (`test_tip_bag_fee_and_deposit_orders_are_stored_with_fees`, Target and Walmart); in `tests/sidecar/test_sidecar_handlers_receipts.py` the new `test_legitimate_receipts_are_imported_and_stored` (four receipts) and `test_ambiguous_or_missing_line_receipt_is_not_imported` (three flags), and two added assertions (order date and stored item quantities) in `test_text_import_stores_story_order`. No production file changed.
- Pass 4: this artifact and `final-qc-pytest.2026-12-06T00-18.md`.
