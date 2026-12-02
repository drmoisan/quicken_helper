# Task Check P2-T3

Timestamp: 2026-12-02T22-05
Command: sh SCRATCH/issue-32-taskcheck.sh quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py
EXIT_CODE: 0
Output Summary: Black 0 (1 file would be left unchanged); Ruff 0 (All checks passed!); Pyright 0 (0 errors); pytest 0 (5 passed). Informational coverage for this selection alone: qif_file_parser_emitter.py 169/269 lines; the other misses outside lines 436-446 are covered by the existing parser test files.

- Changed files: `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py` (new).
- Selection: S8 (the file itself). Rule: a new test file selects itself; no production file changed.

## Deviations From the Named Tests

- `test_parse_malformed_account_group_is_skipped_with_warning` is implemented as `test_parse_malformed_account_group_raises_value_error`. Observed behavior: `_normalize_group_0` raises `ValueError("Expected !Account and !Type separated by ^. Malformed QIF? ...")`, and `parse_transactions` does not catch it, so `parse` raises; no skip and no warning occur. The test name states the observed, designed behavior.
- `test_parse_empty_group_header_and_body_warn` is implemented as `test_parse_empty_group_body_logs_debug`. The transaction-group regex (`^(!Account[^\^]+\^\r?\n!Type:[^\r\n]+\r?\n)([^!]*)`) always captures a non-empty header, so the two `log.warning` branches (empty header, empty header and body; lines 436-446) are not reachable through `parse` or `parse_transactions`; they are reachable only by replacing the private `_PATTERN` attribute and are left uncovered under the plan's private-name rule. The reachable empty-body branch logs at debug level and is asserted through the `monkeypatch`-installed recording logger.
