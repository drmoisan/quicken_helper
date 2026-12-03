# Task Check — [P3-T3]

Timestamp: 2026-12-03T03-33
Command: sh SCRATCH/issue-40-taskcheck.sh quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter "quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_progress.py" <selection>
EXIT_CODE: 0
Output Summary: second run clean: Black 2 files unchanged (exit 0); Ruff `All checks passed!` (exit 0); Pyright `0 errors` (exit 0); pytest 87 passed, 0 failed (exit 0). Parser coverage 282/287 lines and 108/118 branches; the five missing lines and ten missing branches are the Phase 0 misses at their shifted positions (the Phase 0 branch 613->612 in `parse_transactions` is now 673->675). `qif_file_parser_emitter.py` has 697 lines (`wc -l`), below 700; the new test file has 267.

## Restart record

First run: Pyright reported one `reportAssignmentType` error in the new test helper `_assert_events` (list invariance), and `test_parse_result_equals_unhooked_parse` failed because `QuickenFile.emit_qif` raises `ValueError: No section specified for QIF file.` for a parsed file. Both were fixed in the new test file (typed `advance_events` list; the result comparison uses `to_dict()` of each transaction and `QTransaction.__eq__`), and the check was re-run from the first step.

## Changed files

- `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`: keyword-only `progress` and `cancellation` on `__init__` (stored beside `_make_file`; new docstring); `parse_transactions` wraps its entry loop in the hook shape with `total=len(entries)` and gains a docstring and intent comments. `IParserEmitter.parse` and `_parse` are unchanged.
- `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_progress.py` (new; Glob returned no file before creation)

## Fail-before

New constructor keywords: before the change each new test fails with `TypeError` (unexpected keyword argument `progress`). New API; the task check is the evidence (plan [P3-T3]).

## Selection and rule

Rule: files under `tests/` matching `qif_file_parser_emitter` or `QifFileParserEmitter`, the created test file, and `tests/test_import_side_effects.py`.
Selection: `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_progress.py`, `tests/legacy/test_qif_writer_dates_tags.py`, `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py`, `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py`, `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py`, `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_sections.py`, `tests/data_model/qif_parsers_emitters/test_emitter_integration_min.py`, `tests/test_import_side_effects.py`.

Existing-test dispositions: every existing test in the selection constructs the parser without the new keywords and passes unchanged.

## Tests and criteria

| Test | AC |
|---|---|
| `test_parse_reports_start_advance_finish[1]`, `[3]` | AC-11 |
| `test_parse_with_zero_entries_reports_start_zero_and_finish` | AC-11 (n = 0) |
| `test_parse_result_equals_unhooked_parse` | AC-11 |
| `test_text_without_transaction_section_makes_no_reporter_call` | control for unchanged `_parse` routing |
| `test_cancel_after_k_entries_raises_and_finishes_once`, `test_pre_cancelled_token_raises_after_start` | AC-12 |
| `test_advance_error_propagates_and_finishes_once` | AC-18 |
| `test_finish_error_on_success_is_called_once`, `test_finish_error_during_advance_error_chains_context` | spec `### Reporter exceptions` |
