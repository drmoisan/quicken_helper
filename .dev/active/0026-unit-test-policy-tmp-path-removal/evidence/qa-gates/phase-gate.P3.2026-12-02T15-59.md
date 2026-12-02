# Phase Gate P3 (issue #26)

Timestamp: 2026-12-02T15-59
Command: SCRATCH/issue-26-phase-gate.sh P3 U3 quicken_helper/legacy/qdx_probe.py -- --cov=quicken_helper.legacy.qdx_probe --cov-branch --cov-report=term-missing tests/legacy/test_qdx_probe.py (Black --check ., Ruff check --no-fix, Pyright, then PYTHONPATH=SCRATCH launcher pytest -p issue_26_fs_guard over U3, then issue-26-coverage.py --compare U3)
EXIT_CODE: 0
Output Summary: One clean pass. Black `121 files would be left unchanged` (0 findings), Ruff `All checks passed!` (0), Pyright `0 errors, 0 warnings, 0 informations` (0). No architecture-boundary or contract stage is defined. Unit stage: `20 passed`, 0 failed; the guard flagged none of the 14 qdx guarded tests. Coverage comparison with the Phase 0 U3 selection run: `compare result: 0 FAIL`, including covered-branch count (50 -> 50) and `num_branches` equality (80 -> 80), so the `run_probe` branch outcomes of research Q5 are kept.

## Union and Rule

- Union U3: `tests/legacy/test_qdx_probe.py`.
- Rule: the union of the selections of [P3-T1] (the mirrored test file of `quicken_helper/legacy/qdx_probe.py`), [P3-T2], and [P3-T3] (the changed test file).

## Coverage Comparison (selection U3, Phase 0 -> Phase 3)

| Module | Lines | Line % | Covered branches | Branches | Branch % |
|---|---|---|---|---|---|
| `quicken_helper/legacy/qdx_probe.py` | 142/190 -> 148/196 | 74.74 -> 75.51 | 50 -> 50 | 80 -> 80 | 62.50 -> 62.50 |

The six new lines (three helper `def` lines and three helper bodies) are covered; uncovered lines are the pre-existing `main()`, the ZIP container branch, and the import fallback.
