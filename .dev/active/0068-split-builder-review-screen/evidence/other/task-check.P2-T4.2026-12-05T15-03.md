# Task Check — P2-T4

Timestamp: 2026-12-05T15-03
Command: env -u VIRTUAL_ENV poetry run black <five files>; sh SCRATCH/issue-68-static.sh <five files>; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/splits/test_splits_service.py tests/splits/test_splits_repository.py
EXIT_CODE: 0
Output Summary: Black 0 (rewrites on earlier passes, then unchanged), Ruff 0 findings, Pyright 0 errors; pytest 42 passed / 0 failed (29 in `test_splits_service.py`, 13 in `test_splits_repository.py`). Every named test of the task passes, with one test per SB21 transition row. Sizes: `service.py` 470, `review_records.py` 223, `errors.py` 52, `test_splits_service.py` 494, `review_fakes.py` 91 lines.

## Changed files

- quicken_helper/splits/errors.py: adds `ReviewValidationError` (a `ValueError` with a `reason` code) and `ReviewStateError` beside the `ReviewStorageError` of P2-T2.
- quicken_helper/splits/service.py (new): `ReviewService` (`load_inputs`, `build_transaction`, `approve`, `approve_unflagged`, `set_category`, `set_tag`, `row`, `list_rows`) and `BuildOutcome`.
- quicken_helper/splits/review_records.py: gains `ReviewSources`, `ReviewInputs`, `ReviewItemView`, `ReviewRow` (re-exported by `service.py`; see deviations).
- tests/splits/test_splits_service.py (new).
- tests/splits/review_fakes.py (new, test helper): `FakeReviewSources`, `SteppingClock`, `CATEGORY_NAMES`.

## Selection

Rule: mirrored test files of the changed production modules plus every test file that imports one: `tests/splits/test_splits_service.py` (service, errors, records) and `tests/splits/test_splits_repository.py` (errors, repository, records).

## SB21 transition rows and their tests

| Row | Test |
|---|---|
| build, new or changed, no flags -> pending | `test_build_new_unflagged_input_is_pending` |
| build, new or changed, any flag -> flagged | `test_build_new_flagged_input_is_flagged_and_logs_key_only` |
| build, unchanged -> no write | `test_build_unchanged_fingerprint_keeps_state` |
| approve pending -> approved | `test_approve_pending_becomes_approved` |
| approve flagged with splits -> approved, reasons kept | `test_approve_flagged_with_splits_keeps_reasons` |
| approve flagged without splits -> rejected | `test_approve_flagged_without_splits_rejected` |
| approve approved -> unchanged, row returned | `test_approve_approved_row_returns_it_unchanged` |
| approve all unflagged -> pending only | `test_approve_unflagged_approves_only_pending` |
| edit item category -> rebuild | `test_approved_row_returns_to_pending_after_category_edit` |
| edit split tag -> rebuild | `test_approved_row_returns_to_pending_after_tag_edit` |

## Commands

| Step | Command | Exit code |
|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check <five files>` | 0 |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix <five files>` | 0 (`All checks passed!`) |
| Type check | `env -u VIRTUAL_ENV poetry run pyright <five files>` | 0 (0 errors) |
| Tests | launcher `pytest` over the two files above | 0 (42 passed) |

## Deviations (non-blocking, micro-actions)

- `service.py` reached 542 lines, so its four value dataclasses moved to `quicken_helper/splits/review_records.py` (created in P2-T2) and the fake sources and clock moved to the test helper `tests/splits/review_fakes.py`, keeping every new module under 500 lines.

## Design notes

- `set_tag` applies the override to the item keys stored behind the split at that position: the whole (category, tag) group in `per_category_tag` mode and the single item in `per_item` mode, then rebuilds; it never calls `record_correction`.
- `set_category` validates in this order: empty category (`ReviewValidationError`, reason `empty_category`), unknown transaction (`ReviewStateError`), refund item (`ReviewValidationError`, reason `refund_item`), item outside the transaction (`ReviewStateError`), category outside `category_names()` (`ReviewValidationError`, reason `unknown_category`); then it calls `record_correction(item_key, description, order.retailer, category)` and rebuilds with the stored date and payee and freshly read corrections.
- `_validated_tag` rejects `/`, `:`, and any Unicode `Cc` character (reason `invalid_tag`) after stripping.
- `build_transaction` returns `built`, `unchanged`, or `flagged` and logs flagged builds at INFO with the transaction key and the reason codes only.
- `row` and `list_rows` join each stored build with its current adapted scope (description, category, item flags, allocated amount); a build whose match or order is gone lists with no items.
