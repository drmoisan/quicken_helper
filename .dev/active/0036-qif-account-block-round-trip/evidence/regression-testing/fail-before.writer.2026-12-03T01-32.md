# Fail-Before: Legacy Writer Dates and Tags (Issue #36, [P3-T1] and [P3-T2])

Timestamp: 2026-12-03T01-32
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/legacy/test_qif_writer_dates_tags.py -rA --cov=quicken_helper.legacy.qif_writer --cov-branch --cov-report=term-missing
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: [P3-T1] run: 8 failed, 2 passed. Every failure is an AssertionError and is a row or test named as failing in [P3-T1]; the two labeled controls pass. The [P3-T2] run is appended below.

All node IDs below are in `tests/legacy/test_qif_writer_dates_tags.py`.

## [P3-T1] failing node IDs (all `AssertionError`)

| Node ID | Observed |
|---|---|
| `test_legacy_write_normalizes_date[iso-text]` (AC-8) | `['D2025-01-02'] == ['D01/02/2025']` fails |
| `test_legacy_write_normalizes_date[quicken-two-digit-year]` (AC-8) | `["D01/02'25"] == ['D01/02/2025']` fails |
| `test_legacy_write_normalizes_date[date-object]` (AC-8) | `['D2025-01-02'] == ['D01/02/2025']` fails |
| `test_legacy_write_writes_tags[category-and-tag]` (AC-9) | `LFood` written, `LFood/Trip` expected |
| `test_legacy_write_writes_tags[tag-without-category]` (AC-9) | no `L` line written, `L/Trip` expected |
| `test_legacy_write_writes_tags[split-tag]` (AC-9) | `SFood` written, `SFood/Trip` expected |
| `test_legacy_write_tags_survive_reparse` (AC-9) | the transaction tag must be read back (parsed tag empty) |
| `test_legacy_write_merge_shaped_excel_split` (AC-11) | exact text differs (`D2025-01-02`, `SFood`) |

## [P3-T1] passing controls

- `test_legacy_write_normalizes_date[us-text-control]` (`01/02/2025` writes `D01/02/2025`)
- `test_legacy_write_normalizes_date[unparseable-control]` (`bad` writes `Dbad`)

## [P3-T2] run (2026-12-03T01-33)

Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/legacy/test_qif_to_csv_unit.py -rA --cov=quicken_helper.legacy.qif_writer --cov-branch --cov-report=term-missing
EXIT_CODE: 1 (expected 1); 1 failed, 5 passed.

- `tests/legacy/test_qif_to_csv_unit.py::test_write_qif_basic_bank_record_in_memory` — `AssertionError` on the updated date assertion (`D01/02/2025` expected; the writer still writes `D2025-01-02`).
- The other 5 tests in the file pass.

Writer text for these records: `FEATURE/evidence/regression-testing/writer-text.before.2026-12-03T01-32.md`.
