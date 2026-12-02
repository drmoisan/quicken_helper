# Task Check P3-T3 (issue #26)

Timestamp: 2026-12-02T15-58
Command: SCRATCH/issue-26-task-check.sh P3-T3 tests/legacy/test_qdx_probe.py -- tests/legacy/test_qdx_probe.py (Black --check and Ruff --no-fix over the changed file; Pyright; launcher pytest over the selection; issue-26-ac-checks.py --task P3-T3)
EXIT_CODE: 0
Output Summary: Second pass clean. First pass: Black reported the file would be reformatted (exit 1); `black` was applied and the check restarted from step 1. Second pass: Black `1 file would be left unchanged` (0), Ruff `All checks passed!` (0), Pyright `0 errors, 0 warnings, 0 informations` (0), launcher pytest `20 passed` (0), ac-checks `22 PASS, 0 FAIL` (0); C0 (whole file) and C9 print PASS (AC-5).

- Changed files: `tests/legacy/test_qdx_probe.py`.
- Selection: `tests/legacy/test_qdx_probe.py` (the changed test file).
- Change: the three `run_probe` tests use stub `qdx` and QIF paths (`_StubPath`, which gains `exists()` returning `True`), relative output paths under `Path("probe_out")`, and a per-test `_ProbeIoRecorder` whose bound methods are patched over `qdx.ensure_dir`, `qdx.write_bytes`, and `qdx.write_text` and log each call in order. `_mk_qif` is removed. The original input bytes and the three input combinations of spec AC-5 are kept: `out=None` with a QIF stub (all six original assertions plus an empty call log); a `.txt` output with a QIF stub (`ensure_dir` received `out.parent`, the report path holds text equal to the returned report, every returned artifact was written through `write_bytes`, one name contains `00000004`, and the call log is directory, artifacts in returned order, report last); a directory output with `qif=None` (`ensure_dir` received the directory, `<dir>/qdx_probe_report.txt` holds non-empty text, the report is non-empty).
