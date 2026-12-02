# Task Check P3-T1 (issue #26)

Timestamp: 2026-12-02T15-54
Command: SCRATCH/issue-26-task-check.sh P3-T1 quicken_helper/legacy/qdx_probe.py -- tests/legacy/test_qdx_probe.py (Black --check and Ruff --no-fix over the changed file; Pyright; launcher pytest over the selection; issue-26-ac-checks.py --task P3-T1)
EXIT_CODE: 0
Output Summary: Black `1 file would be left unchanged` (0), Ruff `All checks passed!` (0), Pyright `0 errors, 0 warnings, 0 informations` (0), launcher pytest `12 passed` (0), ac-checks `30 PASS, 0 FAIL` (0); C0 and C7 print PASS (AC-7, AC-9 docstrings).

- Changed files: `quicken_helper/legacy/qdx_probe.py`.
- Selection: `tests/legacy/test_qdx_probe.py`. Rule: the mirrored test file of the changed production module; a search of `tests/` for `qdx_probe` and `run_probe` returns no other test file.
- Change: adds `ensure_dir(path: Path) -> None`, `write_bytes(path: Path, data: bytes) -> None`, and `write_text(path: Path, text: str) -> None` beside `read_bytes`, each with a Google-style docstring stating it is a thin boundary wrapper that propagates `OSError`, one statement, and no branch; `run_probe` calls them at the output-directory creation, artifact write, and report write sites, in the same order. Every BASE function signature is unchanged (C7 signature check).
