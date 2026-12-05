# Test Baseline Citation (remediation cycle 1)

Timestamp: 2026-12-05T02-37
Command: none (citation of the orchestration Phase 0 baseline artifacts; no test suite runs in the remediation Phase 0)
EXIT_CODE: 0
Output Summary: Cites the orchestration Phase 0 baseline runs; the four production files of this cycle are new in the feature and are judged against the thresholds, with their pre-remediation figures as the no-drop reference.

## Cited Phase 0 baseline artifacts

- `FEATURE/evidence/baseline/pytest-coverage-baseline.2026-12-04T23-12.md`: 1918 passed, 0 failed; totals line 99.42%, branch 97.9%.
- `FEATURE/evidence/baseline/jest-coverage-baseline.2026-12-04T23-12.md`: 57 suites and 590 tests passed, 0 failed; totals line 100%, branch 100%.

## Files of this cycle

The four production files edited by this cycle are new in the feature, so the orchestration `Phase 0 baseline` holds no pre-change run for them; they are judged against the thresholds (85% line, 75% branch). The pre-remediation figures below, from `FEATURE/evidence/qa-gates/coverage-per-file.2026-12-05T00-35.md`, are the no-drop reference for [P3-T5].

| File | Pre-remediation line | Pre-remediation branch |
|---|---|---|
| quicken_helper/categories/binding.py | 100.0% | 100.0% |
| quicken_helper/sidecar/handlers_categories.py | 100.0% | 100.0% |
| desktop/renderer/settings/settingsState.ts | 100.0% | 100.0% |
| desktop/renderer/settings/SettingsView.tsx | 100.0% | 100.0% |
