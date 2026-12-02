# Task Check P2-T1 (issue #26)

Timestamp: 2026-12-02T15-51
Command: SCRATCH/issue-26-task-check.sh P2-T1 quicken_helper/legacy/qfx_to_txns.py -- tests/legacy/test_qfx_to_txn.py (Black --check and Ruff --no-fix over the changed file; Pyright; launcher pytest over the selection; issue-26-ac-checks.py --task P2-T1)
EXIT_CODE: 0
Output Summary: Black `1 file would be left unchanged` (0), Ruff `All checks passed!` (0), Pyright `0 errors, 0 warnings, 0 informations` (0), launcher pytest `5 passed` (0; the existing tests still read real files at this point, as the plan states), ac-checks `9 PASS, 0 FAIL` (0); C0 and C5 print PASS (AC-7).

- Changed files: `quicken_helper/legacy/qfx_to_txns.py`.
- Selection: `tests/legacy/test_qfx_to_txn.py`. Rule: the mirrored test file of the changed production module; a search of `tests/` for `qfx_to_txns` and `parse_qfx` returns no other test file.
- Change: imports `open_for_read` from `quicken_helper.utilities.core_util`; `parse_qfx` reads the text with `open_for_read(p, binary=False, encoding="utf-8", errors="ignore")` before the `try` and opens the binary handle for `parser_cls.parse` with `open_for_read(p, binary=True)` inside it. No signature, branch, or other behavior change (C5 signature check passes for `_to_date`, `_tx`, and `parse_qfx`).
