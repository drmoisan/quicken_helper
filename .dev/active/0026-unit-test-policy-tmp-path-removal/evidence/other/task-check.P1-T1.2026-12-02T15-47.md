# Task Check P1-T1 (issue #26)

Timestamp: 2026-12-02T15-47
Command: SCRATCH/issue-26-task-check.sh P1-T1 tests/controllers/test_qif_loader_protocol.py -- tests/controllers/test_qif_loader_protocol.py (Black --check and Ruff --no-fix over the changed file; Pyright; launcher pytest over the selection; issue-26-ac-checks.py --task P1-T1)
EXIT_CODE: 0
Output Summary: Second pass clean. First pass: Black reported the file would be reformatted (exit 1); `black` was applied and the check restarted from step 1. Second pass: Black `1 file would be left unchanged` (0), Ruff `All checks passed!` (0), Pyright `0 errors, 0 warnings, 0 informations` (0), launcher pytest `7 passed` (0), ac-checks `6 PASS, 0 FAIL` (0); C0 and C1 print PASS.

- Changed files: `tests/controllers/test_qif_loader_protocol.py`.
- Selection: `tests/controllers/test_qif_loader_protocol.py`. Rule: the changed file is a test file, so the selection is that file (no production file changed).
- Change: `test_load_transactions_with_stats_returns_stats` drops `tmp_path` and the in-function `ql` and `dataclass` imports, patches `ql.open_for_read` with an annotated recording fake that returns `io.StringIO` of the unchanged input text, passes `Path("test.qif")`, tightens `lines_read > 0` to `lines_read == 3`, and adds an assertion on the recorded open arguments (assert count 6, BASE 5).
