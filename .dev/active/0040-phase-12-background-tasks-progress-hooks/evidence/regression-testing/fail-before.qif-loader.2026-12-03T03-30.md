# Fail-Before — QIF Loader Cancellation Re-Raise (AC-13) [P3-T2]

Timestamp: 2026-12-03T03-30
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/controllers/test_qif_loader_progress.py
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 1 failed, 1 passed, against the unmodified `quicken_helper/controllers/qif_loader.py`. The failure is the named `[expect-fail]` test with the named exception; the labeled control passes. Black (after one formatting pass of the new file), Ruff, and Pyright are clean on the new test file.

## Failing node

- `tests/controllers/test_qif_loader_progress.py::test_load_transactions_with_stats_reraises_operation_cancelled`
  - Exception: `Failed: DID NOT RAISE <class 'quicken_helper.utilities.progress.OperationCancelledError'>`
  - Cause: the broad `except Exception` in `load_transactions_with_stats` converts the `OperationCancelledError` raised by the parse into a `ParseStats` error.

## Passing control

- `tests/controllers/test_qif_loader_progress.py::test_load_transactions_with_stats_converts_other_errors` (a `ValueError` still yields `[]` and the stats error `Parse error: broken`).

## Static checks on the new test file

| Step | Exit | Result |
|---|---|---|
| `black --check` | 0 | 1 file would be left unchanged (after `black` reformatted the new file once) |
| `ruff check --no-fix` | 0 | All checks passed! |
| `pyright` | 0 | 0 errors |
