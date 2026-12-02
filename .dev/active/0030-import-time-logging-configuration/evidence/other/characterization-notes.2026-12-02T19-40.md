# Characterization Notes - qif_file_parser_emitter.py ([P2-T2], remediation cycle 1)

Timestamp: 2026-12-02T19-40
Command: poetry run python SCRATCH/issue-30-parser-probe.py (public-input probe), and env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_sections.py tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py --cov=quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter --cov-branch --cov-report=term-missing (debug measurement, not gate evidence)
EXIT_CODE: 0
Output Summary:
- Regions not reachable through public input (observed, not changed):
  - `_normalize_group`: the blank-header branches (header and body both blank; header blank with body present). The transaction pattern always captures a non-empty `!Account ... !Type:` header, so these branches stay uncovered. The blank-body branch is reachable and is covered by `test_parse_account_header_without_transactions_yields_no_transactions`.
  - The `except` around the security record in `_parse_transaction_entry`: `from_dict(QTag, security_data)` ignores keys that are not `QTag` fields, so it does not raise for security input.
  - `parse_transactions` called before `parse` raises `AttributeError`, because `_PATTERN` is assigned in `parse`. Tests enter through `parse`.
- Characterized current behavior asserted as observed:
  - Investment transactions: the `Y`, `I`, `Q`, `O` values are collected and stored under the record key `_security`, which is not a `QTransaction` field, so `from_dict` drops them and `security` keeps its default value (`test_parse_investment_transaction_accepts_security_fields`).
  - `_is_account_list`: an `!Account` header is treated as a transaction header only when the line four positions later starts with `!Type:`. The tests use the two-field header form (`N`, `T`), which is classified as a transaction header. A header with more fields would be classified as an account list; no test asserts that path.
  - `parse_category_entry` reports unknown codes with the text `while parsing tag entry`, and the category and tag entry parsers log `Error constructing IAccount`; the tests assert the `Unknown field code` prefix only.
  - A split without a `$` line raises `ValueError` (`Error constructing ISplit ...`), wrapping the `QSplit` constructor `TypeError`.
- Debug measurement (S3 plus S4 only): 254/269 lines; remaining misses are the regions above plus defensive guards (`norm` out-of-range at the start index, blank-line skips, and `_normalize_group_0` malformed-header paths).
- No production file was changed.
