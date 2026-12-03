# Task Check [P2-T2] (F3 fix)

Timestamp: 2026-12-03T00-02
Command: sh SCRATCH/issue-34-taskcheck.sh (Black check, Ruff --no-fix, Pyright on the changed files; launcher pytest of S-PARSE with --cov=quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter --cov-branch --cov-report=term-missing); grep -n '_security"' quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py
EXIT_CODE: 0
Output Summary: Black 0 (3 files unchanged), Ruff 0 (All checks passed!), Pyright 0 (0 errors); pytest 45 passed, 0 failed, including the three [P2-T1] tests (round trip in the form recorded in deviation.F3-round-trip). qif_file_parser_emitter.py 264/269 lines, 102/112 branches (96%, informational; the `Error constructing ISecurity` branch is now covered). Grep for `_security"` in the parser returned no match (exit 1).

- Changed files: quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py (`_FIELD_MAP["SecurityTransaction"]` maps `Y` to `name`; `_parse_transaction_entry` stores `from_dict(QSecurity, security_data)` under `rec["security"]`; `QSecurity` imported; `QTag` is still used by the tag parser and stays), tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py (F3 docstring sentence), tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py (round-trip test re-parses under the input header; see the deviation record).
- Selection rule: S-PARSE Grep tokens `qif_file_parser_emitter`, `QifFileParserEmitter`.
- Selection: tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py, tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py, tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_sections.py, tests/data_model/qif_parsers_emitters/test_emitter_integration_min.py.
- Deviation: `FEATURE/evidence/other/deviation.F3-round-trip.*.md` (AC-9 left unchecked).
