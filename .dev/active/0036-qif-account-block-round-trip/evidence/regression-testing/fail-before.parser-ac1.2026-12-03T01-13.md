# Fail-Before: Parser AC-1 (Issue #36, [P1-T1])

Timestamp: 2026-12-03T01-13
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py --cov=quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter --cov-branch --cov-report=term-missing
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 1 failed, 11 passed. The only failure is the restored account-block round trip, with AssertionError on the re-parse count (0 transactions), matching the issue #34 record.

## Failing node IDs

- `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py::test_investment_security_survives_emit_and_reparse` — `AssertionError: the emitted transaction must parse again` / `assert 0 == 1` (`len([])`).

## Other tests in the file

All 11 other tests pass and are unchanged.
