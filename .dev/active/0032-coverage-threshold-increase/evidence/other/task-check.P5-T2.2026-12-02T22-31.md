# Task Check P5-T2

Timestamp: 2026-12-02T22-31
Command: sh SCRATCH/issue-32-taskcheck.sh quicken_helper.legacy.qif_writer tests/legacy/test_qif_writer_legacy_write.py
EXIT_CODE: 0
Output Summary: Black 0 (1 file would be left unchanged); Ruff 0 (All checks passed!); Pyright 0 (0 errors); pytest 0 (11 passed). Informational coverage for this selection alone: `write_qif` and `legacy_write` (lines 395-587) have no missed line or branch; the other misses in qif_writer.py (filters and CSV writers) are covered by the existing `tests/legacy/test_qif_writer*.py` files.

- Changed files: `tests/legacy/test_qif_writer_legacy_write.py` (new).
- Selection: S17 (the file itself). Rule: a new test file selects itself; no production file changed.
- `open` is replaced on `quicken_helper.legacy.qif_writer` through `monkeypatch.setattr(..., raising=False)` with a recorder returning a non-closing `io.StringIO`; every `write_qif` call passes `ensure_parent=False`.
- `test_legacy_write_address_sequence` has an additional `empty-sequence` case, which covers the `546->551` branch (falsy non-string address) inside the task's named test.
- Remaining uncovered in the unit: line 142 (`_emit_multiline_field` empty value) is unreachable from `legacy_write`, which checks `memo` first; lines 177-180 and 183-188 of `_open_for_write` belong to the `ensure_parent` and binary paths that the plan excludes.
