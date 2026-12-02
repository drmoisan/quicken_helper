# Task Check P1-T3 (issue #26)

Timestamp: 2026-12-02T15-49
Command: SCRATCH/issue-26-task-check.sh P1-T3 tests/legacy/test_qif_writer_extra.py -- tests/legacy/test_qif_writer_extra.py (Black --check and Ruff --no-fix over the changed file; Pyright; launcher pytest over the selection; issue-26-ac-checks.py --task P1-T3)
EXIT_CODE: 0
Output Summary: Black `1 file would be left unchanged` (0), Ruff `All checks passed!` (0), Pyright `0 errors, 0 warnings, 0 informations` (0), launcher pytest `7 passed` (0, including the unchanged CRLF and LF CSV tests), ac-checks `21 PASS, 0 FAIL` (0); C0, C2, and C3 print PASS for this file (AC-6).

- Changed files: `tests/legacy/test_qif_writer_extra.py`.
- Selection: `tests/legacy/test_qif_writer_extra.py`. Rule: the changed file is a test file, so the selection is that file.
- Change: adds the same `_capture_qif` helper (kept in this file because `tests/` has no importable support module) and reworks the three `write_qif` tests: the empty-input test asserts the opener call count `== 1` and the captured text `== ""`; the other two keep their present and absent line checks on the captured text. `_capture_csv_and_args`, `_capture_csv_text`, and the CRLF and LF tests equal BASE (C3).
