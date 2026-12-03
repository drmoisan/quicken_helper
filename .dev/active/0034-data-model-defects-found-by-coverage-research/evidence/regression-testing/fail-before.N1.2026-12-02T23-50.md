# Fail-Before: N1 ([P1-T3])

Timestamp: 2026-12-02T23-50
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/data_model/q_wrapper/test_qif_transaction_regressions.py -rA --cov=quicken_helper.data_model.q_wrapper.q_transaction --cov-branch --cov-report=term-missing
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 2 failed, 4 passed on the tree before the N1 fix. The CLEARED and RECONCILED cases fail with AssertionError (emitted `CEnumClearedStatus.CLEARED` and `CEnumClearedStatus.RECONCILED`); the NOT_CLEARED and UNKNOWN cases pass, as the plan expects (AC-13 fail-before).

## Failing tests

| Node ID | Exception | Observed |
|---|---|---|
| tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_emit_qif_writes_cleared_status_value[EnumClearedStatus.CLEARED-C*] | AssertionError | `['CEnumClearedStatus.CLEARED'] == ['C*']` |
| tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_emit_qif_writes_cleared_status_value[EnumClearedStatus.RECONCILED-CR] | AssertionError | `['CEnumClearedStatus.RECONCILED'] == ['CR']` |

## Passing cases

- test_emit_qif_writes_cleared_status_value[EnumClearedStatus.NOT_CLEARED-None]
- test_emit_qif_writes_cleared_status_value[EnumClearedStatus.UNKNOWN-None]
- The two F1 tests (fixed in [P1-T2]).
