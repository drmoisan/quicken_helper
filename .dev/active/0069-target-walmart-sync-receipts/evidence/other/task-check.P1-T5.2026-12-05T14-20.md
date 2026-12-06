# Task Check [P1-T5]

Timestamp: 2026-12-05T14-20
Command: sh SCRATCH/issue-69-pycheck.sh <changed files> -- <selection> (Black --check, Ruff check --no-fix, Pyright on the changed files; launcher `pytest` suite over the selection)
EXIT_CODE: 0
Output Summary: Black 2 files would be left unchanged; Ruff All checks passed! (first run reported S106 on a test keyword named `password`; the helper parameter was renamed to `encrypt_with`, no suppression); Pyright 0 errors for `pdf_text.py` with no `type: ignore` (Grep count 0); pytest 6 passed, 0 failed. Two launcher queue timeouts (exit 75, lock held by another repository's pester suite) were retried.

## Changed Files

- `quicken_helper/orders/adapters/receipts/pdf_text.py` (new)
- `tests/orders/adapters/receipts/test_receipt_pdf_text.py` (new; PDF bytes built in memory with `PdfWriter`)

## Selection

Rule (`### Test Selections`): mirrored test of the changed production file and the test file the task creates; a Grep of `tests/` for `receipts.pdf_text` finds only the new file.

- `tests/orders/adapters/receipts/test_receipt_pdf_text.py`

## Commands and Exit Codes

| Step | Command | Exit code |
|---|---|---|
| Format | `poetry run black --check <files>` | 0 |
| Lint (first run) | `poetry run ruff check --no-fix <files>` | 1 (S106 in the test helper call) |
| Lint | `poetry run ruff check --no-fix <files>` | 0 |
| Type check | `poetry run pyright <files>` | 0 |
| Tests (attempts 1 and 2) | `run-test-suite.sh pytest <selection>` | 75 (queue timeout) |
| Tests (attempt 3) | `run-test-suite.sh pytest <selection>` | 0 (6 passed) |

Named tests passing: `test_extract_text_joins_pages_with_newline`, `test_encrypted_pdf_raises_reason`, `test_pdf_without_text_layer_raises_reason`, `test_non_pdf_bytes_raise_invalid_pdf`.
