# Fail-Before: MatchSession Registry Accessors ([P2-T1])

Timestamp: 2026-12-03T02-25
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <S-MS selection plus tests/controllers/test_match_session_registry.py and tests/test_import_side_effects.py> --cov=quicken_helper.controllers.match_session --cov-branch --cov-report=term-missing (via SCRATCH/issue-38-taskcheck.sh)
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 9 failed, 99 passed against the unmodified quicken_helper/controllers/match_session.py. Every failure is AttributeError for an accessor that does not exist yet; the four labeled pass-before controls pass.

## Failing Node IDs (each `AttributeError`)

| Node ID | Exception |
|---|---|
| tests/controllers/test_match_session_registry.py::test_match_unmatch_rematch_keeps_views_consistent | AttributeError: 'MatchSession' object has no attribute 'excel_index_for' |
| tests/controllers/test_match_session_registry.py::test_value_equal_bank_transactions_stay_distinct_by_index | AttributeError: 'MatchSession' object has no attribute 'excel_index_for' |
| tests/controllers/test_match_session_registry.py::test_index_lookups_return_partner_or_none | AttributeError: 'MatchSession' object has no attribute 'excel_index_for' |
| tests/controllers/test_match_session_registry.py::test_index_lookups_reject_out_of_range[b-neg] | AttributeError: 'MatchSession' object has no attribute 'excel_index_for' |
| tests/controllers/test_match_session_registry.py::test_index_lookups_reject_out_of_range[b-len] | AttributeError: 'MatchSession' object has no attribute 'excel_index_for' |
| tests/controllers/test_match_session_registry.py::test_index_lookups_reject_out_of_range[e-neg] | AttributeError: 'MatchSession' object has no attribute 'bank_index_for' |
| tests/controllers/test_match_session_registry.py::test_index_lookups_reject_out_of_range[e-len] | AttributeError: 'MatchSession' object has no attribute 'bank_index_for' |
| tests/controllers/test_match_session_registry.py::test_pair_indices_sorted_copy | AttributeError: 'MatchSession' object has no attribute 'pair_indices' |
| tests/controllers/test_match_session_registry.py::test_pairing_snapshot_json_round_trip | AttributeError: 'MatchSession' object has no attribute 'pairing_snapshot' |

The six named tests account for the nine failing cases (`test_index_lookups_reject_out_of_range` has four parameters).

## Pass-Before Controls

Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <four control node IDs> -rA (exit 0, 4 passed):

- test_auto_match_discards_manual_matches: PASSED
- test_auto_match_return_equals_pairs: PASSED
- test_manual_unmatch_without_indices_is_noop: PASSED
- test_manual_unmatch_both_indices_removes_both_pairs: PASSED

Every other selected test (S-MS selection and `tests/test_import_side_effects.py`) passed.
