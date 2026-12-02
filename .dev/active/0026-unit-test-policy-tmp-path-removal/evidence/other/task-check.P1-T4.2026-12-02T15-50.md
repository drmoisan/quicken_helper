# Task Check P1-T4 (issue #26)

Timestamp: 2026-12-02T15-50
Command: SCRATCH/issue-26-task-check.sh P1-T4 tests/legacy/test_qif_to_csv_unit.py -- tests/legacy/test_qif_to_csv_unit.py (Black --check and Ruff --no-fix over the changed file; Pyright; launcher pytest over the selection; issue-26-ac-checks.py --task P1-T4)
EXIT_CODE: 0
Output Summary: Second pass clean. First pass: Ruff reported TC006 (`Add quotes to type expression in typing.cast()`) for `cast(Path, _StubPath())` (exit 1); the call was changed to `cast("Path", _StubPath())` and the check restarted from step 1. Second pass: Black `1 file would be left unchanged` (0), Ruff `All checks passed!` (0), Pyright `0 errors` (0), launcher pytest `6 passed` (0), ac-checks `7 PASS, 0 FAIL` (0); C0 and C4 print PASS.

- Changed files: `tests/legacy/test_qif_to_csv_unit.py`.
- Selection: `tests/legacy/test_qif_to_csv_unit.py`. Rule: the changed file is a test file, so the selection is that file.
- Change: `test__open_for_write_uses_builtins_open` drops `tmp_path` and passes `cast("Path", stub)`, where the stub's `parent.mkdir(*, parents, exist_ok)` records its arguments; the `builtins.open` patch and the in-function `_open_for_write` import statement are unchanged (BASE-identical); added assertions check `parents=True` and `exist_ok=True` (assert count 3, BASE 1). The `memfs` tests are unchanged.
- Observation for later tasks: Ruff rule TC006 rejects an unquoted type in `typing.cast`, so the C8 literal `cast(Path` of [P3-T2] cannot coexist with a clean Ruff run without a suppression, which AC-10 forbids.
