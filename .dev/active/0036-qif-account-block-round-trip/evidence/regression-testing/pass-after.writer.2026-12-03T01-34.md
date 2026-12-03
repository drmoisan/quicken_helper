# Pass-After: Legacy Writer Dates and Tags (Issue #36, [P3-T3])

Timestamp: 2026-12-03T01-34
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <S-WRITE selection> --cov=quicken_helper.legacy.qif_writer --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Output Summary: 124 passed, 0 failed over S-WRITE after the writer fix (`_qif_date_text` and `_category_tag_text` helpers in `legacy_write`). Every [P3-T1] and [P3-T2] test passes (AC-8, AC-9, AC-11). Module coverage (informational): 239 statements, 4 missed (lines 142, 183, 186, 188, all outside the changed code); 106 branches, 4 partial.

## Previously failing tests now passing

- `tests/legacy/test_qif_writer_dates_tags.py::test_legacy_write_normalizes_date[iso-text]`, `[quicken-two-digit-year]`, `[date-object]` (AC-8)
- `tests/legacy/test_qif_writer_dates_tags.py::test_legacy_write_writes_tags[category-and-tag]`, `[tag-without-category]`, `[split-tag]` (AC-9)
- `tests/legacy/test_qif_writer_dates_tags.py::test_legacy_write_tags_survive_reparse` (AC-9)
- `tests/legacy/test_qif_writer_dates_tags.py::test_legacy_write_merge_shaped_excel_split` (AC-11)
- `tests/legacy/test_qif_to_csv_unit.py::test_write_qif_basic_bank_record_in_memory` (AC-8)

Controls `[us-text-control]` and `[unparseable-control]` still pass.

## Selection (S-WRITE: tokens `qif_writer`, `legacy_write`, `write_qif`; 11 files)

`tests/legacy/test_qif_to_csv_unit.py`, `tests/legacy/test_qif_writer_dates_tags.py`, `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py`, `tests/legacy/test_qif_writer_legacy_write.py`, `tests/gui_viewers/test_merge_tab_actions.py`, `tests/gui_viewers/test_convert_tab.py`, `tests/legacy/test_qif_writer_extra.py`, `tests/legacy/test_qif_writer.py`, `tests/legacy/test_qif_writer_filters.py`, `tests/gui_viewers/test_merge_tab.py` (run, not edited), `tests/controllers/test_io_service.py`.

## Existing-test dispositions (unchanged files, passing in this run)

- Every writer test in `tests/legacy/test_qif_writer.py`, `tests/legacy/test_qif_writer_extra.py`, `tests/legacy/test_qif_writer_legacy_write.py`, and `tests/legacy/test_qif_writer_filters.py`.
- `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py::test_legacy_write_prints_flat_record`.

File size: `qif_writer.py` is 631 lines (at or below 700). Writer text after the fix: `FEATURE/evidence/regression-testing/writer-text.after.2026-12-03T01-34.md`.
