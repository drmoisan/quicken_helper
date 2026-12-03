# Transfer Overwrite Fail-Before

Timestamp: 2026-12-03T13-52
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/controllers/test_match_excel_transfers.py
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 2 failed in 3.40s. Both failures are assertion failures from the unguarded `apply_excel_splits`; no ImportError, TypeError, or Pyright error (Black, Ruff, and Pyright on the file passed).

## Failures

- `tests/controllers/test_match_excel_transfers.py::test_apply_keeps_transfer_category_and_splits`
  - `AssertionError: category overwritten: ''` (`assert '' == '[Savings]'`)
- `tests/controllers/test_match_excel_transfers.py::test_apply_keeps_transfer_split_line`
  - `AssertionError: splits replaced: [QSplit(category='Food', amount=Decimal('-8'), memo='', tag=''), QSplit(category='Home', amount=Decimal('-4.50'), memo='', tag='')]` (the original `[Savings]` split line was replaced by the Excel splits)

These tests are tagged `[expect-fail]` in [P1-T1] and are made to pass by [P1-T3].
