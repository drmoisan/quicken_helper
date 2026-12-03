# Coverage Per File

Timestamp: 2026-12-03T14-13
Command: poetry run python SCRATCH/issue-58-coverage.py --files <ten production code files>; --compare-all phase0; --compare-all phase0-jest
EXIT_CODE: 0
Output Summary: `--files` prints PASS for all ten files; `--compare-all phase0` reports 83 files, 0 FAIL (totals line 99.33% to 99.34%, branch 97.60% to 97.62%); `--compare-all phase0-jest` reports 47 files, 0 FAIL (totals 100% to 100%) (AC21).

## `--files` (final snapshot)

| File | Line | Branch | Phase 0 baseline (line / branch) | Result |
|---|---|---|---|---|
| quicken_helper/controllers/transfer_guard.py | 100.00% | 100.00% | new file | PASS |
| quicken_helper/controllers/match_excel.py | 98.84% | 96.55% | 98.80% / 96.43% | PASS |
| quicken_helper/controllers/category_match_session.py | 100.00% | 100.00% | 100.00% / 100.00% | PASS |
| quicken_helper/sidecar/context.py | 100.00% | 100.00% | 100.00% / 100.00% | PASS |
| quicken_helper/sidecar/handlers_session.py | 100.00% | 100.00% | 100.00% / 100.00% | PASS |
| desktop/renderer/merge/rowFormat.ts | 100.00% (statements 100.00%) | 100.00% | 100.00% / 100.00% | PASS |
| quicken_helper/legacy/qif_writer.py | 98.35% | 96.36% | 98.33% / 96.23% | PASS |
| quicken_helper/utilities/csv_profiles.py | 100.00% | 100.00% | 100.00% / 100.00% | PASS |
| quicken_helper/controllers/pipeline.py | 100.00% | 100.00% | 100.00% / 100.00% | PASS |
| quicken_helper/controllers/conversion_pipeline.py | 100.00% | 100.00% | 100.00% / 100.00% | PASS |

Thresholds: Python 85% line and 75% branch (root `CLAUDE.md`); `rowFormat.ts` at the 100% Jest `Phase 0 baseline`.

## Baseline comparison

- `--compare-all phase0`: `compare-all phase0: 83 files, 0 FAIL; total then line 99.33% branch 97.60%, now line 99.34% branch 97.62%`.
- `--compare-all phase0-jest`: `compare-all phase0-jest: 47 files, 0 FAIL; total then line 100.00% branch 100.00%, now line 100.00% branch 100.00%`.
- The uncovered lines of `match_excel.py` and `qif_writer.py` are pre-existing lines outside the changed hunks; every changed line is covered.
