# Review Follow-ups

Timestamp: 2026-12-03T01-51
Command: none (orchestrator record of non-blocking findings in `code-review.2026-12-03T01-47.md`)
EXIT_CODE: 0
Output Summary: four non-blocking findings recorded for a later change; none is fixed on this branch.

- `_qif_date_text` in `quicken_helper/legacy/qif_writer.py` passes dates through `to_date`, which reads digit-only text as a spreadsheet serial number (`"2"` is written as `D01/02/1900`; `"99999999"` raises `OverflowError`). The docstring states that unparseable text is written unchanged. No current flow produces such values.
- A blank line between `^` and `!Type:Bank` still classifies the block as an account list (unchanged behavior). An empty account record (`!Account`, `^`, `!Type:Bank`) now fails the parse with `ValueError` where it previously returned no transactions.
- The test name `test_is_valid_accepts_blank_category_with_splits` no longer describes the date-only rule it checks.
- The AC-17 verification clause names `evidence/other/`; the CI record is `evidence/qa-gates/ci-run.2026-12-03T01-44.md`. `ac-verification.2026-12-03T01-39.md` predates the CI run and lists AC-17 as pending.
