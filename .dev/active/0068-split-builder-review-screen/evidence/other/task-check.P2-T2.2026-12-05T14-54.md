# Task Check — P2-T2

Timestamp: 2026-12-05T14-54
Command: env -u VIRTUAL_ENV poetry run black <four files>; sh SCRATCH/issue-68-static.sh <four files>; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/splits/test_splits_repository.py
EXIT_CODE: 0
Output Summary: Black 0 (one rewrite of `repository.py` on the first pass, then unchanged), Ruff 0 findings, Pyright 0 errors; pytest 13 passed / 0 failed, including the ten named tests of the task and three supporting tests (`test_approve_changes_pending_and_flagged_only`, `test_get_returns_none_for_unknown_key`, `test_storage_unavailable_error_propagates_unchanged`). Sizes: `repository.py` 435, `review_records.py` 135, `errors.py` 19 lines.

## Changed files

- quicken_helper/splits/repository.py (new): `SplitReviewRepository(database, *, clock)` with `save_build`, `get`, `list_rows`, `approve`, `approve_unflagged`, `tag_overrides`, `set_tag_override`.
- quicken_helper/splits/review_records.py (new; see deviations): `ReviewState`, `StoredItemAllocation`, `StoredSplit`, `SplitBuildRecord`, `BuildWrite`, re-exported by `repository.py`.
- quicken_helper/splits/errors.py (new; see deviations): `ReviewStorageError`.
- tests/splits/test_splits_repository.py (new).

## Selection

Rule: the mirrored test file of each changed production module plus every test file that imports one. `tests/splits/test_splits_repository.py` imports `repository`, `errors`, and (through the repository) `review_records`; no other test module imports them yet.

## Commands

| Step | Command | Exit code |
|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check <four files>` | 0 |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix <four files>` | 0 (`All checks passed!`) |
| Type check | `env -u VIRTUAL_ENV poetry run pyright <four files>` | 0 (0 errors) |
| Tests | launcher `pytest tests/splits/test_splits_repository.py` | 0 (13 passed) |

## Deviations (non-blocking, micro-actions)

- `quicken_helper/splits/errors.py` is created in this task with `ReviewStorageError` only, because the repository raises it and P2-T4 (which names the file) runs later; P2-T4 adds `ReviewValidationError` and `ReviewStateError`.
- The record dataclasses moved to the new module `quicken_helper/splits/review_records.py`, because `repository.py` reached 539 lines and every new module must stay under 500 lines.

## Design notes

- `save_build` reads the stored fingerprint and, when it differs, deletes the build row (cascade removes its lines and item allocations) and inserts the new build, lines, and allocations in one transaction; the new state is `flagged` when the result carries any flag, otherwise `pending`, and `approved_at` resets to null.
- `approve(key)` updates only a non-approved row and returns whether a row changed; the SB21 rules (rejecting a flagged build without splits, returning an approved row unchanged) belong to the service (P2-T4).
- `set_tag_override(retailer, order_id, item_keys, tag)` deletes the overrides of the listed items and inserts the new tag unless it is empty, so an empty tag clears the override.
- A `SQLAlchemyError` is logged at WARNING with the error type name only and raised as `ReviewStorageError` with the cause chained.
