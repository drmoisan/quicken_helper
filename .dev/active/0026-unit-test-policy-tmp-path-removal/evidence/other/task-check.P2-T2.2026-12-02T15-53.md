# Task Check P2-T2 (issue #26)

Timestamp: 2026-12-02T15-53
Command: SCRATCH/issue-26-task-check.sh P2-T2 tests/legacy/test_qfx_to_txn.py -- tests/legacy/test_qfx_to_txn.py (Black --check and Ruff --no-fix over the changed file; Pyright; launcher pytest over the selection; issue-26-ac-checks.py --task P2-T2)
EXIT_CODE: 0
Output Summary: Second pass clean. First pass: Black reported the file would be reformatted (exit 1) and two C6 lines failed because the multi-line `monkeypatch.setattr(` call split the asserted token across lines; `black` was applied (it joined each call onto one line) and the check restarted from step 1. Second pass: Black `1 file would be left unchanged` (0), Ruff `All checks passed!` (0), Pyright `0 errors` (0), launcher pytest `9 passed` (0), ac-checks `17 PASS, 0 FAIL` (0); C0 and C6 print PASS (AC-9 for `parse_qfx`).

- Changed files: `tests/legacy/test_qfx_to_txn.py`.
- Selection: `tests/legacy/test_qfx_to_txn.py`. Rule: the changed file is a test file, so the selection is that file.
- Change: the two `parse_qfx` tests drop `tmp_path`, patch `qfx.open_for_read` with a recording fake (`io.StringIO(text)` for `binary=False`, `io.BytesIO` for `binary=True`), keep the fake `ofxparse` modules and every dict-field assertion, and assert the recorded `(binary, encoding, errors)` sequence `(False, "utf-8", "ignore")` then `(True, None, None)`. Four tests are added, each installing a failing fake `ofxparse` through `monkeypatch.setitem(sys.modules, "ofxparse", ...)` and `monkeypatch.setattr(..., raising=False)`: empty text returns `[]`; an unterminated `<STMTTRN>` block returns `[]`; a non-numeric `TRNAMT` yields amount `"0.00"`; a `FileNotFoundError` raised by the fake propagates and only the text read is attempted.
- Collected count: 9 (Phase 0: 5).
