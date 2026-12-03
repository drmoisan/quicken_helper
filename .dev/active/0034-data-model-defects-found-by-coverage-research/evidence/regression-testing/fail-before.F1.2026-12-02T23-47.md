# Fail-Before: F1 ([P1-T1])

Timestamp: 2026-12-02T23-46
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_emit_qif_without_splits_writes_category_line tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_default_instances_do_not_share_splits tests/controllers/test_match_excel_workflows.py::test_apply_excel_splits_keeps_category_for_excel_without_splits -rA
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 3 failed in 4.09s on the pre-fix tree (q_transaction.py unchanged). All three failures are AssertionError, as the plan expects (AC-1, AC-2, AC-3 fail-before).

## Failing tests

| Node ID | Exception | Observed |
|---|---|---|
| tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_emit_qif_without_splits_writes_category_line | AssertionError | emitted lines are `D1/2'25`, `U-1`, `T-1`, `L--Split--`, `S`, `$0`, ...; `LFood` absent |
| tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_default_instances_do_not_share_splits | AssertionError | `first.splits is second.splits` is True (shared `_MISSING_SPLITS` list) |
| tests/controllers/test_match_excel_workflows.py::test_apply_excel_splits_keeps_category_for_excel_without_splits | AssertionError | bank category is `''` after `apply_excel_splits`, expected `Food` |
