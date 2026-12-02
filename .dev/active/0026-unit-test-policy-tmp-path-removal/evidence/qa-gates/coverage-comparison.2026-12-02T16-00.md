# Coverage Comparison: Final vs Phase 0 Baseline (AC-12, issue #26)

Timestamp: 2026-12-02T16-00
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-26-coverage.py --save final --compare baseline --files all
EXIT_CODE: 0
Output Summary: `compare result: 0 FAIL` (245 PASS lines). Every file under `quicken_helper/` has line percent, branch percent, and covered branch count at or above its Phase 0 baseline figure; totals rise and both thresholds hold. No new file appeared under `quicken_helper/`.

- Baseline artifact: `evidence/baseline/pytest-coverage-baseline.2026-12-02T15-41.md` (the lexicographically greatest `pytest-coverage-baseline.*.md`).
- Final run artifact: `evidence/qa-gates/final-qc-pytest.2026-12-02T16-00.md`.

| Scope | Lines (baseline -> final) | Line % | Covered branches | Branches | Branch % |
|---|---|---|---|---|---|
| TOTAL | 2789/4338 -> 2800/4346 | 64.29 -> 64.43 (threshold 64) | 594 -> 595 (required 593) | 1346 -> 1346 | 44.13 -> 44.21 (threshold 44) |
| `quicken_helper/legacy/qdx_probe.py` | 142/190 -> 148/196 | 74.74 -> 75.51 | 50 -> 50 | 80 -> 80 | 62.50 -> 62.50 |
| `quicken_helper/legacy/qfx_to_txns.py` | 80/85 -> 85/87 | 94.12 -> 97.70 | 16 -> 17 | 20 -> 20 | 80.00 -> 85.00 |
| `quicken_helper/controllers/qif_loader.py` | 35/40 -> 35/40 | 87.50 -> 87.50 | 0 -> 0 | 0 | n/a |
| `quicken_helper/legacy/qif_writer.py` | 213/228 -> 213/228 | 93.42 -> 93.42 | 83 -> 83 | 102 | 81.37 -> 81.37 |
| `quicken_helper/utilities/core_util.py` | 98/151 -> 98/151 | 64.90 -> 64.90 | 41 -> 41 | 76 | 53.95 -> 53.95 |

New and changed code: the three new `qdx_probe` helpers and their `run_probe` call sites are covered (six new covered lines, no new branch); the `qfx_to_txns` import and both `open_for_read` blocks are covered. The branch margin above the 44% floor grows from one covered branch to two (595 against 593 required).
