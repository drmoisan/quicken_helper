# Task Check P1-T2 (issue #26)

Timestamp: 2026-12-02T15-48
Command: SCRATCH/issue-26-task-check.sh P1-T2 tests/legacy/test_qif_writer.py -- tests/legacy/test_qif_writer.py (Black --check and Ruff --no-fix over the changed file; Pyright; launcher pytest over the selection; issue-26-ac-checks.py --task P1-T2)
EXIT_CODE: 0
Output Summary: Black `1 file would be left unchanged` (0), Ruff `All checks passed!` (0), Pyright `0 errors, 0 warnings, 0 informations` (0), launcher pytest `8 passed` (0), ac-checks `21 PASS, 0 FAIL` (0); C0, C2, and C3 print PASS for this file.

- Changed files: `tests/legacy/test_qif_writer.py`.
- Selection: `tests/legacy/test_qif_writer.py`. Rule: the changed file is a test file, so the selection is that file.
- Change: adds `_capture_qif(monkeypatch, txns, **kwargs)`, which patches `qw._open_for_write` with a fake accepting `(path, binary=False, *, ensure_parent, newline, encoding, **kwargs)`, builds `io.StringIO(newline=newline)`, records `encoding`, `ensure_parent`, `newline`, `path`, and the call count, and captures the text in `close()`. The four `write_qif` tests call it on `Path("out.qif")`; their substring and order assertions are unchanged; the UTF-8 test asserts the captured encoding is `"utf-8"` and that the text re-encoded with it and decoded as UTF-8 contains `PCafé\n` and ends with `^`. `_capture_csv` and the CSV tests are unchanged (C3).
