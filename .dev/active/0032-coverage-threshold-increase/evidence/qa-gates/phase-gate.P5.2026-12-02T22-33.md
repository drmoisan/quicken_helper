# Phase Gate P5

Timestamp: 2026-12-02T22-33
Command: sh SCRATCH/issue-32-phasegate.sh tests/legacy/test_qdx_probe_cli.py tests/legacy/test_qif_writer_legacy_write.py tests/legacy/test_qfx_to_txn.py
EXIT_CODE: 0
Output Summary: Black `--check .` exit 0 (148 files would be left unchanged); Ruff `check --no-fix` exit 0 (All checks passed!); Pyright exit 0 (0 errors, 0 warnings); launcher pytest over the union S16 to S18 exit 0 (34 passed, 0 failed).

- Form: the [P1-T6] form (repo-wide format, lint, and type check, then the unit stage over the union of the phase's task selections).
- Union: S16 `tests/legacy/test_qdx_probe_cli.py`; S17 `tests/legacy/test_qif_writer_legacy_write.py`; S18 `tests/legacy/test_qfx_to_txn.py`.
- Integration stage: runs in CI for phase gates.
