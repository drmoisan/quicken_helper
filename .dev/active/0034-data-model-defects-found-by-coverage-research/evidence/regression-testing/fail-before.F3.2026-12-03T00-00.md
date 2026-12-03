# Fail-Before: F3 ([P2-T1])

Timestamp: 2026-12-03T00-00
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py -rA --cov=quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter --cov-branch --cov-report=term-missing
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 3 failed, 9 passed on the tree before the F3 fix. The replaced test and the round-trip test fail with AssertionError; the malformed-value test fails because nothing is raised (pytest `Failed: DID NOT RAISE <class 'ValueError'>`), as the plan expects (AC-8, AC-9 fail-before).

## Failing tests

| Node ID | Exception | Observed |
|---|---|---|
| tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py::test_parse_investment_transaction_accepts_security_fields | AssertionError | `txn.security` is the default `QSecurity(name='', price=0, ...)`, expected `QSecurity(name='ACME', price=10, quantity=3, commission=1)` |
| tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py::test_investment_security_survives_emit_and_reparse | AssertionError | `the emitted transaction must parse again`: the re-parse of the emitted text returned 0 transactions |
| tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py::test_parse_malformed_security_value_raises | Failed (DID NOT RAISE) | `Iabc` is stored in an ignored `QTag` field, so no ValueError is raised |

## Observation

The round-trip test fails at its first assertion (re-parse count 0) rather than at the security comparison. The cause of the empty re-parse is examined after the F3 fix in [P2-T2]; when it lies outside F3, `## Stop Conditions` (AC-9 round-trip exception) applies.
