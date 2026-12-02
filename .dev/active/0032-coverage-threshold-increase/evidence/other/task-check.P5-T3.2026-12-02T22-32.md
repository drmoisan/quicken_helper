# Task Check P5-T3

Timestamp: 2026-12-02T22-32
Command: sh SCRATCH/issue-32-taskcheck.sh quicken_helper.legacy.qfx_to_txns tests/legacy/test_qfx_to_txn.py
EXIT_CODE: 0
Output Summary: Black 0 (1 file would be left unchanged); Ruff 0 (All checks passed!); Pyright 0 (0 errors); pytest 0 (12 passed). qfx_to_txns.py 87/87 lines and 20/20 branches (from 85/87 and 17/20 at the Phase 0 baseline).

- Changed files: `tests/legacy/test_qfx_to_txn.py` (extended).
- Added tests for the [P0-T5] rows `63, 68->94, 77`: `test_parse_qfx_missing_ofxparser_uses_fallback` (line 63), `test_parse_qfx_without_accounts_returns_empty` (`68->94`), `test_parse_qfx_skips_accounts_without_transactions` (line 77).
- Selection: S18 (the file itself). Rule: an extended test file selects itself; no production file changed.
- In-memory content is supplied by patching `open_for_read` on `quicken_helper.legacy.qfx_to_txns`; the fake `ofxparse` module is installed with `monkeypatch.setitem(sys.modules, ...)`, and its `OfxParser` attribute is set with `monkeypatch.setattr(..., raising=False)`, so no suppression was added.
