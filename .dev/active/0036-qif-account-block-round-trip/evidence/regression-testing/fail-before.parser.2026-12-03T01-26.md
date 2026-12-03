# Fail-Before: Parser Account Blocks (Issue #36, [P1-T2])

Timestamp: 2026-12-03T01-26
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py -rA --cov=quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter --cov-branch --cov-report=term-missing
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 13 failed, 8 passed. Every failure is an AssertionError and is a row or test named as failing in [P1-T2]; every labeled pass-before control passes. An earlier run of the same selection, made before Black reformatted the new file, gave the same 13 failed and 8 passed after six queue-timeout retries (exit 75, another repository held the test lock).

All node IDs are in `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py`.

## Failing node IDs (all `AssertionError`)

| Node ID | Assertion message |
|---|---|
| `test_bank_round_trip_through_account_block` (AC-2) | the account-block input must yield one transaction (first parse yields 0) |
| `test_emit_transactions_two_accounts_reparse` (AC-3) | every emitted transaction must parse again (count 0) |
| `test_account_block_classified_as_transaction[n-t-d]` (AC-4) | no account list expected |
| `test_account_block_classified_as_transaction[n-t-d-text]` (AC-4) | no account list expected |
| `test_account_block_classified_as_transaction[n-t-d-l]` (AC-4) | no account list expected |
| `test_account_block_classified_as_transaction[n-t-balance]` (AC-4) | no account list expected |
| `test_account_block_classified_as_transaction[n-only]` (AC-4) | no account list expected |
| `test_account_block_classified_as_transaction[lower-case-header]` (AC-4) | no account list expected |
| `test_account_block_classified_as_transaction[ccard]` (AC-4) | no account list expected |
| `test_account_block_classified_as_transaction[invst]` (AC-4) | no account list expected |
| `test_account_block_classified_as_transaction[oth-a]` (AC-4) | no account list expected |
| `test_account_list_stays_account[one-record-cat-offset-4]` (AC-5) | an account section expected (classified Transaction) |
| `test_parse_full_file_with_account_list_and_register` (AC-6) | both list accounts expected (the register block is read as a third list account; 0 transactions) |

## Passing controls (pass before the fix)

- `test_account_block_classified_as_transaction[n-t-control]`
- `test_account_list_stays_account[multi-record-control]`
- `test_account_list_stays_account[one-record-end-of-input-control]`
- `test_account_list_stays_account[one-record-clear-autoswitch-control]`
- `test_account_list_stays_account[one-record-cat-offset-5-control]`
- `test_account_list_stays_account[option-autoswitch-control]`
- `test_account_list_stays_account[no-caret-before-header-control]`
- `test_account_list_stays_account[no-caret-end-of-input-control]`
