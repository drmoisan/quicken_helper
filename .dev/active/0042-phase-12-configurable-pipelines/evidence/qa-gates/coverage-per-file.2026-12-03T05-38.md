# Coverage per File and Baseline Comparison

Timestamp: 2026-12-03T05-38
Command: python SCRATCH/issue-42-coverage.py --files; python SCRATCH/issue-42-coverage.py --compare-all phase0; python SCRATCH/issue-42-coverage.py --totals-compare phase0
EXIT_CODE: 0
Output Summary: `--files` prints `PASS` for both new production files (100% line, 100% branch). `--compare-all phase0` compares 81 files: 1 existing file changed, and its coverage increased; it prints no `FAIL` line. `--totals-compare phase0` prints `OK` for both repository totals. No existing file and no total lost coverage.

Consumed artifact: `FEATURE/evidence/qa-gates/final-qc-pytest.2026-12-03T05-37.md` (saved report `SCRATCH/issue-42-cov-final.json`). Baseline: `FEATURE/evidence/baseline/pytest-coverage-baseline.2026-12-03T04-55.md` (saved report `SCRATCH/issue-42-cov-phase0.json`).

## New Production Files (AC-26)

| File | Line | Branch | Result |
|---|---|---|---|
| `quicken_helper/controllers/pipeline.py` | 95/95 = 100.00% | 26/26 = 100.00% | PASS |
| `quicken_helper/controllers/conversion_pipeline.py` | 94/94 = 100.00% | 16/16 = 100.00% | PASS |

`quicken_helper/controllers/conversion_io.py` does not exist because the production contingency was not applied.

## Existing Files Whose Figures Changed (AC-27)

| File | Phase 0 line | Final line | Phase 0 branch | Final branch | Result |
|---|---|---|---|---|---|
| `quicken_helper/gui_viewers/convert_tab.py` | 177/236 | 206/236 | 30/58 | 44/58 | increase (no edit to the file; exercised by the parity test) |

All other existing files have figures equal to Phase 0. The comparison uses exact fractions; the helper reports 81 files compared, 1 changed, and `FAIL count: 0`.

## Repository Totals (AC-27)

| Metric | Phase 0 | Final | Threshold (`CLAUDE.md`) | Result |
|---|---|---|---|---|
| Line | 4204/4448 = 94.51% | 4422/4637 = 95.36% | >= 85% | OK, PASS |
| Branch | 1229/1342 = 91.58% | 1285/1384 = 92.85% | >= 75% | OK, PASS |
