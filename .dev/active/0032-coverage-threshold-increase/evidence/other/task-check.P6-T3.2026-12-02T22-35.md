# Task Check P6-T3

Timestamp: 2026-12-02T22-35
Command: sh SCRATCH/issue-32-taskcheck.sh quicken_helper.gui_viewers.csv_profiles tests/gui_viewers/test_csv_profiles.py
EXIT_CODE: 0
Output Summary: Black 0 (1 file would be left unchanged); Ruff 0 (All checks passed!); Pyright 0 (0 errors); pytest 0 (2 passed). csv_profiles.py 30/30 lines and 4/4 branches for this selection alone.

- Changed files: `tests/gui_viewers/test_csv_profiles.py` (new).
- Selection: S21 (the file itself). Rule: a new test file selects itself; no production file changed.
- Both writers receive a fake path whose `open()` returns a non-closing `io.StringIO`; the CSV text is asserted from memory, and the open options (`"w"`, UTF-8, `newline=""`) are asserted.
