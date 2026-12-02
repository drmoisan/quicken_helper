# Phase Gate P2 (issue #26)

Timestamp: 2026-12-02T15-53
Command: SCRATCH/issue-26-phase-gate.sh P2 U2 quicken_helper/legacy/qfx_to_txns.py -- --cov=quicken_helper.legacy.qfx_to_txns --cov-branch --cov-report=term-missing tests/legacy/test_qfx_to_txn.py (Black --check ., Ruff check --no-fix, Pyright, then PYTHONPATH=SCRATCH launcher pytest -p issue_26_fs_guard over U2, then issue-26-coverage.py --compare U2)
EXIT_CODE: 0
Output Summary: One clean pass. Black `121 files would be left unchanged` (0 findings), Ruff `All checks passed!` (0), Pyright `0 errors, 0 warnings, 0 informations` (0). No architecture-boundary or contract stage is defined. Unit stage: `9 passed`, 0 failed; the guard flagged none of the six qfx guarded tests. Coverage comparison with the Phase 0 U2 selection run: `compare result: 0 FAIL`, including `num_branches` equality (20 -> 20).

## Union and Rule

- Union U2: `tests/legacy/test_qfx_to_txn.py`.
- Rule: the union of the selections of [P2-T1] (the mirrored test file of `quicken_helper/legacy/qfx_to_txns.py`) and [P2-T2] (the changed test file).

## Coverage Comparison (selection U2, Phase 0 -> Phase 2)

| Module | Lines | Line % | Covered branches | Branches | Branch % |
|---|---|---|---|---|---|
| `quicken_helper/legacy/qfx_to_txns.py` | 80/85 -> 85/87 | 94.12 -> 97.70 | 16 -> 17 | 20 -> 20 | 80.00 -> 85.00 |

Term-missing after the change: lines 63 and 77 and partial branch 68->94 remain uncovered (the ofxparse `OfxParser is None` raise, an account without transactions, and an empty accounts list); the new unterminated-block test covers the `j == -1` exit of the fallback scan.
