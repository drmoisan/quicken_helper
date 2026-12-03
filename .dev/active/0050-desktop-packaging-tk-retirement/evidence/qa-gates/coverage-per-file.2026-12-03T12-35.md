# Coverage Per File

Timestamp: 2026-12-03T12-35
Command: poetry run python SCRATCH/issue-50-coverage.py --files <7 files>; --compare-all phase0; --compare-all phase0-jest (via sh SCRATCH/issue-50-p3t3.sh)
EXIT_CODE: 0
Output Summary: `--files` prints PASS for all seven listed files. `--compare-all phase0`: 0 FAIL, 11 DELETED (the `quicken_helper/gui_viewers/` modules), every other file OK. `--compare-all phase0-jest`: 0 FAIL, every file OK. Thresholds from `CLAUDE.md`: 85 line, 75 branch.

Consumed artifacts: `SCRATCH/issue-50-saved-phase0.json` and `SCRATCH/issue-50-saved-phase0-jest.json` (Phase 0, from `evidence/baseline/pytest-coverage-baseline.2026-12-03T12-04.md` and `jest-coverage-baseline.2026-12-03T12-05.md`); `SCRATCH/issue-50-saved-final.json` and `SCRATCH/issue-50-saved-final-jest.json` (final, from `evidence/qa-gates/final-qc-pytest.2026-12-03T12-33.md` and `final-qc-jest.2026-12-03T12-34.md`).

## Listed Files

| File | Phase 0 line | Phase 0 branch | Final line | Final branch | Result |
|---|---|---|---|---|---|
| `quicken_helper/controllers/transaction_filters.py` | new (was `gui_viewers/helpers.py`: 100.00) | new (100.00) | 100.00 | 100.00 | PASS |
| `quicken_helper/utilities/csv_profiles.py` | new (was `gui_viewers/csv_profiles.py`: 100.00) | new (100.00) | 100.00 | 100.00 | PASS |
| `quicken_helper/controllers/conversion_pipeline.py` | 100.00 | 100.00 | 100.00 | 100.00 | PASS, no drop |
| `quicken_helper/controllers/io_service.py` | 100.00 | 100.00 | 100.00 | 100.00 | PASS, no drop |
| `quicken_helper/sidecar/__main__.py` | 100.00 | 100.00 | 100.00 | 100.00 | PASS, no drop |
| `desktop/main/sidecar-command.ts` | new | new | 100.00 | 100.00 | PASS |
| `desktop/main/index.ts` | 100.00 | 100.00 | 100.00 | 100.00 | PASS, no drop |

Also modified: `desktop/main/python-command.ts` 100.00/100.00 to 100.00/100.00 (OK).

## Totals

| Suite | Phase 0 line | Phase 0 branch | Final line | Final branch |
|---|---|---|---|---|
| pytest | 96.04 | 93.50 | 99.33 | 97.60 |
| Jest | 100.00 | 100.00 | 100.00 | 100.00 |

The pytest total rose because the deleted `gui_viewers` modules (including `scaling.py` at 22.58/8.82) left the denominator; no remaining file dropped.
