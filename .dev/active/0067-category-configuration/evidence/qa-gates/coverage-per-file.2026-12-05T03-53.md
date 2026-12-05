# Coverage per file (remediation cycle 1)

Timestamp: 2026-12-05T03-53
Command: poetry run python SCRATCH/issue-67-coverage.py --files quicken_helper/categories/binding.py quicken_helper/sidecar/handlers_categories.py desktop/renderer/settings/settingsState.ts desktop/renderer/settings/SettingsView.tsx (reading artifacts/python/coverage.json from final-qc-pytest.2026-12-05T03-36.md and artifacts/typescript/coverage/coverage-summary.json from final-qc-jest.2026-12-05T03-52.md)
EXIT_CODE: 0
Head: f7fee405abe26471c5c02fa403e7706477738851
Output Summary: --files prints PASS for all four files (thresholds 85% line, 75% branch); no file is below its [P0-T2] pre-remediation figure; repo-wide totals do not drop against either Phase 0 baseline.

## Per-file figures

The four files are new in the feature, so the orchestration `Phase 0 baseline` holds no pre-change run for them; they are judged against the thresholds. The delta column compares with the pre-remediation figures recorded in `FEATURE/evidence/remediation-baseline/test-baseline-citation.2026-12-05T02-37.md`.

| File | Line | Branch | Verdict | Pre-remediation (line / branch) | Delta |
|---|---|---|---|---|---|
| quicken_helper/categories/binding.py | 100.0% | 100.0% | PASS | 100.0% / 100.0% | none |
| quicken_helper/sidecar/handlers_categories.py | 100.0% | 100.0% | PASS | 100.0% / 100.0% | none |
| desktop/renderer/settings/settingsState.ts | 100.0% | 100.0% | PASS | 100.0% / 100.0% | none |
| desktop/renderer/settings/SettingsView.tsx | 100.0% | 100.0% | PASS | 100.0% / 100.0% | none |

New and changed code of this cycle: every new line and branch of the four files is covered (100% line and branch for each file).

## Repo-wide totals

| Suite | Phase 0 baseline | Final (this cycle) | Result |
|---|---|---|---|
| pytest (`pytest-coverage-baseline.2026-12-04T23-12.md`) | line 99.42%, branch 97.9% | line 99.51%, branch 98.17% | no drop |
| Jest (`jest-coverage-baseline.2026-12-04T23-12.md`) | line 100%, branch 100% | line 100%, branch 100% | no drop |

No `omit`, `exclude`, or `coveragePathIgnorePatterns` entry was added; `pyproject.toml` and `jest.config.cjs` are unchanged since CYCLE_BASE.
