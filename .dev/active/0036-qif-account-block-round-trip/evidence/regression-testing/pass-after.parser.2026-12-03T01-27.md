# Pass-After: Parser Account Blocks (Issue #36, [P1-T3])

Timestamp: 2026-12-03T01-27
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <S-PARSE selection> --cov=quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Output Summary: 66 passed, 0 failed over S-PARSE after the `_is_account_list` fix. Every [P1-T1] and [P1-T2] test passes (AC-1 to AC-6), including the 8 pass-before controls. Module coverage (informational): 278 statements, 5 missed; 118 branches, 10 partial; none of the missed lines or branches is in `_is_transaction_type_header` or `_is_account_list`.

## Selection (S-PARSE: tokens `qif_file_parser_emitter`, `QifFileParserEmitter`)

- `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py`
- `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py`
- `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py`
- `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_sections.py`
- `tests/data_model/qif_parsers_emitters/test_emitter_integration_min.py`

## Previously failing tests now passing

- `test_qif_file_parser_emitter_transactions.py::test_investment_security_survives_emit_and_reparse` (AC-1)
- `test_qif_file_parser_emitter_account_blocks.py::test_bank_round_trip_through_account_block` (AC-2)
- `test_qif_file_parser_emitter_account_blocks.py::test_emit_transactions_two_accounts_reparse` (AC-3)
- the nine non-control rows of `test_account_block_classified_as_transaction` (AC-4)
- `test_account_list_stays_account[one-record-cat-offset-4]` (AC-5)
- `test_parse_full_file_with_account_list_and_register` (AC-6)

## Existing-test dispositions (unchanged files)

- `test_qif_file_parser_emitter_sections.py::test_break_into_sections_classifies_headers`: unchanged, passing in this run.
- `test_qif_file_parser_emitter_edges.py`: `test_parse_malformed_account_group_raises_value_error`, `test_parse_unparseable_account_is_skipped`, `test_parse_empty_group_body_logs_debug`, `test_parse_account_section_builds_accounts`: unchanged, passing in this run.
- The `_header()` tests of `test_qif_file_parser_emitter_transactions.py`: unchanged, passing in this run.
- `tests/controllers/test_qif_loader_protocol.py::test_parse_qif_unified_protocol_reads_patched_stream` and `tests/data_model/q_wrapper/test_qif_account.py`: outside the S-PARSE token selection; unchanged; verified in the final full suite ([P4-T2]).

File size: `qif_file_parser_emitter.py` is 634 lines (at or below 700).
