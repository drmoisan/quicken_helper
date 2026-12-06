# Task Check [P1-T1]

Timestamp: 2026-12-05T13-54
Command: sh SCRATCH/issue-69-pycheck.sh <changed files> -- <selection> (Black --check, Ruff check --no-fix, Pyright on the changed files; launcher `pytest` suite over the selection)
EXIT_CODE: 0
Output Summary: Black 6 files would be left unchanged (first run reformatted `amounts.py`; rerun clean); Ruff All checks passed!; Pyright 0 errors; pytest 47 passed, 0 failed.

## Changed Files

- `quicken_helper/orders/adapters/__init__.py` (new, no import statement)
- `quicken_helper/orders/adapters/receipts/__init__.py` (new)
- `quicken_helper/orders/adapters/receipts/amounts.py` (new)
- `quicken_helper/orders/adapters/receipts/lines.py` (new)
- `tests/orders/adapters/receipts/test_receipt_amounts.py` (new)
- `tests/orders/adapters/receipts/test_receipt_lines.py` (new)

## Selection

Rule (`### Test Selections`): mirrored tests of the changed production files plus the test files the task creates; a Grep of `tests/` for `quicken_helper.orders.adapters` finds only the two new files.

- `tests/orders/adapters/receipts/test_receipt_amounts.py`
- `tests/orders/adapters/receipts/test_receipt_lines.py`

## Commands and Exit Codes

| Step | Command | Exit code |
|---|---|---|
| Format (first run) | `poetry run black --check <files>` | 1 (amounts.py would be reformatted) |
| Format fix | `poetry run black quicken_helper/orders/adapters/receipts/amounts.py` | 0 |
| Format | `poetry run black --check <files>` | 0 |
| Lint | `poetry run ruff check --no-fix <files>` | 0 |
| Type check | `poetry run pyright <files>` | 0 |
| Tests | `run-test-suite.sh pytest <selection>` | 0 (47 passed) |

Named tests passing: `test_amount_token_accepts_valid_forms`, `test_amount_token_rejects_invalid_forms`, `test_amount_token_sign_and_commas`, `test_amount_token_requires_whitespace_or_line_start_before_it`, `test_normalize_newlines_replaces_crlf_and_lone_cr_only`, `test_split_lines_is_lossless`, `test_classify_preserves_count_order_and_text`, `test_each_kind_matches_its_rule`, `test_lowest_order_kind_wins`, `test_keywords_match_whole_words_case_insensitively`.
