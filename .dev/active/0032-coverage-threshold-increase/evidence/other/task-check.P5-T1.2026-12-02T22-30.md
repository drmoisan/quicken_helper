# Task Check P5-T1

Timestamp: 2026-12-02T22-30
Command: sh SCRATCH/issue-32-taskcheck.sh quicken_helper.legacy.qdx_probe tests/legacy/test_qdx_probe_cli.py tests/legacy/test_qdx_probe.py
EXIT_CODE: 0
Output Summary: Black 0 (2 files would be left unchanged); Ruff 0 (All checks passed!); Pyright 0 (0 errors); pytest 0 (31 passed). Informational coverage with the existing qdx_probe tests: qdx_probe.py 189/196 lines, 77/80 branches (from 148/196 and 50/80 at the Phase 0 baseline).

- Changed files: `tests/legacy/test_qdx_probe_cli.py` (new).
- Selection: S16 `tests/legacy/test_qdx_probe_cli.py`; the existing `tests/legacy/test_qdx_probe.py` was added to the run for the informational coverage figure only.
- `read_bytes`, `run_probe`, `sys.argv`, and `Path.exists` are replaced through `monkeypatch.setattr`; the ZIP archive is built with `zipfile.ZipFile(io.BytesIO())`; output is read through `capsys`.
- Remaining misses: lines 33-34 (`zipfile` import failure), 171-172 and 203-204 (decode with `errors="ignore"` cannot raise) have no reachable path; `299->297` and `366->exit` are outside the plan's named tests.
