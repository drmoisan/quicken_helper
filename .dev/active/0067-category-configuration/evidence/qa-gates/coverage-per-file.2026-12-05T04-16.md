# Coverage per file (S9 local-QC gate)

Timestamp: 2026-12-05T04-15
Command: poetry run python SCRATCH/issue-67-coverage.py --files quicken_helper/categories/binding.py quicken_helper/sidecar/handlers_categories.py desktop/renderer/settings/settingsState.ts desktop/renderer/settings/SettingsView.tsx; then --compare r1final (Python) and --compare r1final-ts (TypeScript) against the saved reports of final-qc-pytest.2026-12-05T03-36.md and final-qc-jest.2026-12-05T03-52.md
EXIT_CODE: 0
Head: 75c25e36e14123a6d06e4d833539e8becd40153f
Output Summary: --files prints PASS for all four files (thresholds 85% line, 75% branch); --compare exits 0 for both languages, so no file drops against `coverage-per-file.2026-12-05T03-53.md`; repo-wide totals do not drop against either Phase 0 baseline.

## Per-file figures

| File | Line | Branch | Verdict | Previous (coverage-per-file.2026-12-05T03-53.md) | Delta |
|---|---|---|---|---|---|
| quicken_helper/categories/binding.py | 100.0% | 100.0% | PASS | 100.0% / 100.0% | none |
| quicken_helper/sidecar/handlers_categories.py | 100.0% | 100.0% | PASS | 100.0% / 100.0% | none |
| desktop/renderer/settings/settingsState.ts | 100.0% | 100.0% | PASS | 100.0% / 100.0% | none |
| desktop/renderer/settings/SettingsView.tsx | 100.0% | 100.0% | PASS | 100.0% / 100.0% | none |

The four files are new in the feature and have no pre-change run in the orchestration `Phase 0 baseline`; they are judged against the thresholds and against the previous final-QC figures.

## Repo-wide totals

| Suite | Phase 0 baseline | Final (this run) | Result |
|---|---|---|---|
| pytest (`pytest-coverage-baseline.2026-12-04T23-12.md`) | line 99.42%, branch 97.9% | line 99.51%, branch 98.17% | no drop |
| Jest (`jest-coverage-baseline.2026-12-04T23-12.md`) | line 100%, branch 100% | line 100.0%, branch 100.0% | no drop |
