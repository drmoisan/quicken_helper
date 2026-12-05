# Coverage comparison per changed production file (P6-T5)

Timestamp: 2026-12-05T23-50
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-70-p6-cov.py artifacts/python/coverage.json ; node SCRATCH/issue-70-p6-jest-cov.cjs artifacts/typescript/coverage/coverage-summary.json
EXIT_CODE: 0
Head: 87c168720380a163435b4ec2fc5fa786798802ff
Output Summary: 43 file rows and 2 repo-wide rows, all PASS, 0 FAIL. Post-change figures come from the P6-T3 and P6-T4 runs on the head above; baseline figures come from `evidence/baseline/pytest-baseline.2026-12-05T13-53.md` and `evidence/baseline/jest-baseline.2026-12-05T13-53.md`. Thresholds: line 85%, branch 75% (`CLAUDE.md`).

## Repo-wide

| Gate | Baseline line | Post-change line | Baseline branch | Post-change branch | Result |
|---|---|---|---|---|---|
| pytest | 99.65% (9182 of 9214) | 99.71% (10890 of 10922) | 98.65% (2259 of 2290) | 98.83% (2613 of 2644) | PASS (no drop) |
| Jest | 100% (1897 of 1897) | 100% (2336 of 2336) | 100% (1067 of 1067) | 100% (1434 of 1434) | PASS (no drop) |

## Modified files

| File | Baseline line | Post-change line | Baseline branch | Post-change branch | Result |
|---|---|---|---|---|---|
| `quicken_helper/sidecar/context.py` | 100.00% (126 of 126) | 100.00% (131 of 131) | 100.00% (10 of 10) | 100.00% (10 of 10) | PASS |
| `quicken_helper/sidecar/dispatcher.py` | 100.00% (97 of 97) | 100.00% (99 of 99) | 100.00% (24 of 24) | 100.00% (24 of 24) | PASS |
| `quicken_helper/storage/catalog.py` | 100.00% (21 of 21) | 100.00% (22 of 22) | 100.00% (2 of 2) | 100.00% (2 of 2) | PASS |
| `quicken_helper/settings/model.py` | 100.00% (57 of 57) | 100.00% (62 of 62) | 100.00% (2 of 2) | 100.00% (2 of 2) | PASS |
| `quicken_helper/settings/validation.py` | 100.00% (75 of 75) | 100.00% (81 of 81) | 100.00% (14 of 14) | 100.00% (14 of 14) | PASS |
| `desktop/shared/protocol/v1-methods.ts` | 100% (7 of 7) | 100% (7 of 7) | 100% (0 of 0) | 100% (0 of 0) | PASS |
| `desktop/renderer/app.tsx` | 100% (28 of 28) | 100% (30 of 30) | 100% (18 of 18) | 100% (18 of 18) | PASS |

## New Python files (no pre-change run; judged against the thresholds)

| File | Post-change line | Post-change branch | Result |
|---|---|---|---|
| `quicken_helper/grocery/__init__.py` | 100.00% (0 of 0) | 100.00% (0 of 0) | PASS |
| `quicken_helper/grocery/analysis.py` | 100.00% (111 of 111) | 100.00% (20 of 20) | PASS |
| `quicken_helper/grocery/baseline.py` | 100.00% (32 of 32) | 100.00% (10 of 10) | PASS |
| `quicken_helper/grocery/bls.py` | 100.00% (121 of 121) | 100.00% (34 of 34) | PASS |
| `quicken_helper/grocery/buckets.py` | 100.00% (57 of 57) | 100.00% (12 of 12) | PASS |
| `quicken_helper/grocery/grocery_settings.py` | 100.00% (41 of 41) | 100.00% (4 of 4) | PASS |
| `quicken_helper/grocery/item_source.py` | 100.00% (57 of 57) | 100.00% (16 of 16) | PASS |
| `quicken_helper/grocery/judge.py` | 100.00% (91 of 91) | 100.00% (26 of 26) | PASS |
| `quicken_helper/grocery/line_analysis.py` | 100.00% (100 of 100) | 100.00% (36 of 36) | PASS |
| `quicken_helper/grocery/list_schema.py` | 100.00% (103 of 103) | 100.00% (44 of 44) | PASS |
| `quicken_helper/grocery/lists.py` | 100.00% (72 of 72) | 100.00% (26 of 26) | PASS |
| `quicken_helper/grocery/lists_store.py` | 100.00% (40 of 40) | 100.00% (4 of 4) | PASS |
| `quicken_helper/grocery/migrations.py` | 100.00% (30 of 30) | 100.00% (0 of 0) | PASS |
| `quicken_helper/grocery/model.py` | 100.00% (175 of 175) | 100.00% (8 of 8) | PASS |
| `quicken_helper/grocery/normalize.py` | 100.00% (43 of 43) | 100.00% (22 of 22) | PASS |
| `quicken_helper/grocery/overrides.py` | 100.00% (99 of 99) | 100.00% (36 of 36) | PASS |
| `quicken_helper/grocery/ports.py` | 100.00% (25 of 25) | 100.00% (0 of 0) | PASS |
| `quicken_helper/grocery/report.py` | 100.00% (70 of 70) | 100.00% (12 of 12) | PASS |
| `quicken_helper/grocery/repository.py` | 100.00% (83 of 83) | 100.00% (4 of 4) | PASS |
| `quicken_helper/grocery/units.py` | 100.00% (75 of 75) | 100.00% (20 of 20) | PASS |
| `quicken_helper/grocery/wiring.py` | 100.00% (73 of 73) | 100.00% (2 of 2) | PASS |
| `quicken_helper/sidecar/handlers_grocery.py` | 100.00% (81 of 81) | 100.00% (8 of 8) | PASS |
| `quicken_helper/sidecar/handlers_probe.py` | 100.00% (37 of 37) | 100.00% (6 of 6) | PASS |
| `quicken_helper/sidecar/payloads_grocery.py` | 100.00% (73 of 73) | 100.00% (4 of 4) | PASS |

## New TypeScript files (no pre-change run; judged against the thresholds)

| File | Post-change line | Post-change branch | Result |
|---|---|---|---|
| `desktop/renderer/probe/ProbeView.tsx` | 100% (57 of 57) | 100% (40 of 40) | PASS |
| `desktop/renderer/probe/ProbeViewHost.tsx` | 100% (8 of 8) | 100% (4 of 4) | PASS |
| `desktop/renderer/probe/probeApiAdapter.ts` | 100% (26 of 26) | 100% (12 of 12) | PASS |
| `desktop/renderer/probe/probeParams.ts` | 100% (28 of 28) | 100% (26 of 26) | PASS |
| `desktop/renderer/probe/probeState.ts` | 100% (72 of 72) | 100% (77 of 77) | PASS |
| `desktop/renderer/grocery/GroceryReportHost.tsx` | 100% (8 of 8) | 100% (4 of 4) | PASS |
| `desktop/renderer/grocery/GroceryReportView.tsx` | 100% (54 of 54) | 100% (41 of 41) | PASS |
| `desktop/renderer/grocery/GroceryTransactionRows.tsx` | 100% (19 of 19) | 100% (14 of 14) | PASS |
| `desktop/renderer/grocery/OverrideStatusPanel.tsx` | 100% (6 of 6) | 100% (8 of 8) | PASS |
| `desktop/renderer/grocery/groceryApiAdapter.ts` | 100% (31 of 31) | 100% (14 of 14) | PASS |
| `desktop/renderer/grocery/groceryResults.ts` | 100% (80 of 80) | 100% (74 of 74) | PASS |
| `desktop/renderer/grocery/groceryState.ts` | 100% (48 of 48) | 100% (53 of 53) | PASS |

## Notes

- Type-only files have no executable statement and no row: `desktop/renderer/probe/probeApi.ts`, `desktop/renderer/grocery/groceryApi.ts`, and `desktop/shared/protocol/v1-grocery.ts`. None appears in the Jest coverage summary.
- `quicken_helper/grocery/__init__.py` has no statement; it stays in the measurement and reads 100%.
- No production file was excluded from measurement by this branch; the `jest.config.cjs` change only adds per-file threshold entries.
