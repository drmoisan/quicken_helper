# Defect Note P2-T3

Timestamp: 2026-12-02T22-05
Command: none (review of the test design against the spec `## Known Defects (Follow-ups)`)
EXIT_CODE: 0
Output Summary: Parser edge tests avoid the path of F3; no test asserts a defective result.

- Test file: `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py`.
- F3 (investment security fields stored under `_security` and dropped by `from_dict`): skipped path is any `!Type:Invst` transaction with security codes. No test parses an investment transaction or asserts security fields after parsing.
- Observation (not listed as a defect in the spec): the empty-header warning branches of `_normalize_group` are unreachable through the public parse path, because the group regex requires a non-empty header. Recorded for the orchestrator with the dead-code findings; no test depends on it.
