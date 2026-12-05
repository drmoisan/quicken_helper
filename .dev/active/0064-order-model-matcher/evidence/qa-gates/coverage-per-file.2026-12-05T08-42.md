# Coverage per File: Resolved Production Files (cycle 2)

Timestamp: 2026-12-05T08-42
Command: read artifacts/python/coverage.json (from final-qc-pytest.2026-12-05T08-37.md) and artifacts/typescript/coverage/coverage-summary.json (from final-qc-jest.2026-12-05T08-42.md) through scripts under SCRATCH; compare with the two `Phase 0 baseline` artifacts
EXIT_CODE: 0
Output Summary: the four resolved production files hold 100% line and 100% branch coverage after the merge, equal to the `Phase 0 baseline` (no drop). Repository totals are compared for information only, because the merged denominator adds the #67 files; every production file in both gates is at or above 85% line and 75% branch.

| File | Gate | Baseline line | Baseline branch | Post-merge line | Post-merge branch | Result |
|---|---|---|---|---|---|---|
| quicken_helper/sidecar/context.py | pytest | 100.00% | 100.00% | 100.00% | 100.00% | no drop |
| quicken_helper/sidecar/dispatcher.py | pytest | 100.00% | 100.00% | 100.00% | 100.00% | no drop |
| desktop/shared/protocol/v1-methods.ts | Jest | 100% | 100% | 100% | 100% | no drop |
| desktop/renderer/app.tsx | Jest | 100% | 100% | 100% | 100% | no drop |

| Totals (information) | Baseline line | Baseline branch | Post-merge line | Post-merge branch |
|---|---|---|---|---|
| pytest repository | 99.42% | 97.90% | 99.59% | 98.44% |
| Jest repository | 100% | 100% | 100% | 100% |

Files below threshold: pytest 0 of 147; Jest 0 of 58. Baselines: `evidence/baseline/pytest-coverage-baseline.2026-12-04T23-21.md` and `evidence/baseline/jest-coverage-baseline.2026-12-04T23-23.md`.

New and changed code: the resolved lines of the four production files are covered (each file is at 100% line and branch); the #67 production files brought by the merge are held by their per-file thresholds in both gates and pass.
