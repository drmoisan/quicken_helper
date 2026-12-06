# Coverage comparison per changed production file (P3-T4, remediation cycle 1)

Timestamp: 2026-12-06T01-08
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-70-r1-cov.py artifacts/python/coverage.json ; node SCRATCH/issue-70-p6-jest-cov.cjs artifacts/typescript/coverage/coverage-summary.json
EXIT_CODE: 0
Head: 11b877c7134393f2f8969738e69f1896b3809fa0
Output Summary: 44 file rows and 2 repo-wide rows, all PASS, 0 FAIL. Figures of this run come from the P3-T2 and P3-T3 runs on the head above. The earlier figures come from `coverage-comparison.2026-12-05T23-52.md` (head `87c1687`); the baseline figures come from `evidence/baseline/pytest-baseline.2026-12-05T13-53.md` and `evidence/baseline/jest-baseline.2026-12-05T13-53.md`. Thresholds: line 85%, branch 75% (`CLAUDE.md`). Every production file this cycle changed reads 100% for lines and for branches.

## Repo-wide

| Gate | Baseline line | This run line | Baseline branch | This run branch | Result |
|---|---|---|---|---|---|
| pytest | 99.65% (9182 of 9214) | 99.71% (10968 of 11000) | 98.65% (2259 of 2290) | 98.84% (2645 of 2676) | PASS (no drop) |
| Jest | 100% (1897 of 1897) | 100% (2345 of 2345) | 100% (1067 of 1067) | 100% (1443 of 1443) | PASS (no drop) |

## Files changed in this cycle (required: 100% lines and branches)

| File | Earlier line | This run line | Earlier branch | This run branch | Result |
|---|---|---|---|---|---|
| `quicken_helper/categorization/exclusion.py` | not in the earlier comparison | 100.00% (58 of 58) | not in the earlier comparison | 100.00% (12 of 12) | PASS |
| `quicken_helper/grocery/analysis.py` | 100.00% (111 of 111) | 100.00% (135 of 135) | 100.00% (20 of 20) | 100.00% (30 of 30) | PASS |
| `quicken_helper/grocery/bls.py` | 100.00% (121 of 121) | 100.00% (132 of 132) | 100.00% (34 of 34) | 100.00% (36 of 36) | PASS |
| `quicken_helper/grocery/item_source.py` | 100.00% (57 of 57) | 100.00% (61 of 61) | 100.00% (16 of 16) | 100.00% (18 of 18) | PASS |
| `quicken_helper/grocery/line_analysis.py` | 100.00% (100 of 100) | 100.00% (114 of 114) | 100.00% (36 of 36) | 100.00% (44 of 44) | PASS |
| `quicken_helper/grocery/lists_store.py` | 100.00% (40 of 40) | 100.00% (48 of 48) | 100.00% (4 of 4) | 100.00% (6 of 6) | PASS |
| `quicken_helper/grocery/ports.py` | 100.00% (25 of 25) | 100.00% (26 of 26) | 100.00% (0 of 0) | 100.00% (0 of 0) | PASS |
| `quicken_helper/grocery/repository.py` | 100.00% (83 of 83) | 100.00% (95 of 95) | 100.00% (4 of 4) | 100.00% (10 of 10) | PASS |
| `desktop/renderer/grocery/groceryState.ts` | 100% (48 of 48) | 100% (57 of 57) | 100% (53 of 53) | 100% (62 of 62) | PASS |
| `desktop/renderer/grocery/GroceryReportView.tsx` | 100% (54 of 54) | 100% (54 of 54) | 100% (41 of 41) | 100% (41 of 41) | PASS |

## Other files of the branch diff from BASE (required: no drop against the earlier comparison)

| File | Earlier line | This run line | Earlier branch | This run branch | Result |
|---|---|---|---|---|---|
| `quicken_helper/sidecar/context.py` | 100.00% (131 of 131) | 100.00% (131 of 131) | 100.00% (10 of 10) | 100.00% (10 of 10) | PASS |
| `quicken_helper/sidecar/dispatcher.py` | 100.00% (99 of 99) | 100.00% (99 of 99) | 100.00% (24 of 24) | 100.00% (24 of 24) | PASS |
| `quicken_helper/storage/catalog.py` | 100.00% (22 of 22) | 100.00% (22 of 22) | 100.00% (2 of 2) | 100.00% (2 of 2) | PASS |
| `quicken_helper/settings/model.py` | 100.00% (62 of 62) | 100.00% (62 of 62) | 100.00% (2 of 2) | 100.00% (2 of 2) | PASS |
| `quicken_helper/settings/validation.py` | 100.00% (81 of 81) | 100.00% (81 of 81) | 100.00% (14 of 14) | 100.00% (14 of 14) | PASS |
| `quicken_helper/grocery/__init__.py` | 100.00% (0 of 0) | 100.00% (0 of 0) | 100.00% (0 of 0) | 100.00% (0 of 0) | PASS |
| `quicken_helper/grocery/baseline.py` | 100.00% (32 of 32) | 100.00% (32 of 32) | 100.00% (10 of 10) | 100.00% (10 of 10) | PASS |
| `quicken_helper/grocery/buckets.py` | 100.00% (57 of 57) | 100.00% (57 of 57) | 100.00% (12 of 12) | 100.00% (12 of 12) | PASS |
| `quicken_helper/grocery/grocery_settings.py` | 100.00% (41 of 41) | 100.00% (41 of 41) | 100.00% (4 of 4) | 100.00% (4 of 4) | PASS |
| `quicken_helper/grocery/judge.py` | 100.00% (91 of 91) | 100.00% (91 of 91) | 100.00% (26 of 26) | 100.00% (26 of 26) | PASS |
| `quicken_helper/grocery/list_schema.py` | 100.00% (103 of 103) | 100.00% (103 of 103) | 100.00% (44 of 44) | 100.00% (44 of 44) | PASS |
| `quicken_helper/grocery/lists.py` | 100.00% (72 of 72) | 100.00% (72 of 72) | 100.00% (26 of 26) | 100.00% (26 of 26) | PASS |
| `quicken_helper/grocery/migrations.py` | 100.00% (30 of 30) | 100.00% (30 of 30) | 100.00% (0 of 0) | 100.00% (0 of 0) | PASS |
| `quicken_helper/grocery/model.py` | 100.00% (175 of 175) | 100.00% (175 of 175) | 100.00% (8 of 8) | 100.00% (8 of 8) | PASS |
| `quicken_helper/grocery/normalize.py` | 100.00% (43 of 43) | 100.00% (43 of 43) | 100.00% (22 of 22) | 100.00% (22 of 22) | PASS |
| `quicken_helper/grocery/overrides.py` | 100.00% (99 of 99) | 100.00% (99 of 99) | 100.00% (36 of 36) | 100.00% (36 of 36) | PASS |
| `quicken_helper/grocery/report.py` | 100.00% (70 of 70) | 100.00% (70 of 70) | 100.00% (12 of 12) | 100.00% (12 of 12) | PASS |
| `quicken_helper/grocery/units.py` | 100.00% (75 of 75) | 100.00% (75 of 75) | 100.00% (20 of 20) | 100.00% (20 of 20) | PASS |
| `quicken_helper/grocery/wiring.py` | 100.00% (73 of 73) | 100.00% (73 of 73) | 100.00% (2 of 2) | 100.00% (2 of 2) | PASS |
| `quicken_helper/sidecar/handlers_grocery.py` | 100.00% (81 of 81) | 100.00% (81 of 81) | 100.00% (8 of 8) | 100.00% (8 of 8) | PASS |
| `quicken_helper/sidecar/handlers_probe.py` | 100.00% (37 of 37) | 100.00% (37 of 37) | 100.00% (6 of 6) | 100.00% (6 of 6) | PASS |
| `quicken_helper/sidecar/payloads_grocery.py` | 100.00% (73 of 73) | 100.00% (73 of 73) | 100.00% (4 of 4) | 100.00% (4 of 4) | PASS |
| `desktop/shared/protocol/v1-methods.ts` | 100% (7 of 7) | 100% (7 of 7) | 100% (0 of 0) | 100% (0 of 0) | PASS |
| `desktop/renderer/app.tsx` | 100% (30 of 30) | 100% (30 of 30) | 100% (18 of 18) | 100% (18 of 18) | PASS |
| `desktop/renderer/probe/ProbeView.tsx` | 100% (57 of 57) | 100% (57 of 57) | 100% (40 of 40) | 100% (40 of 40) | PASS |
| `desktop/renderer/probe/ProbeViewHost.tsx` | 100% (8 of 8) | 100% (8 of 8) | 100% (4 of 4) | 100% (4 of 4) | PASS |
| `desktop/renderer/probe/probeApiAdapter.ts` | 100% (26 of 26) | 100% (26 of 26) | 100% (12 of 12) | 100% (12 of 12) | PASS |
| `desktop/renderer/probe/probeParams.ts` | 100% (28 of 28) | 100% (28 of 28) | 100% (26 of 26) | 100% (26 of 26) | PASS |
| `desktop/renderer/probe/probeState.ts` | 100% (72 of 72) | 100% (72 of 72) | 100% (77 of 77) | 100% (77 of 77) | PASS |
| `desktop/renderer/grocery/GroceryReportHost.tsx` | 100% (8 of 8) | 100% (8 of 8) | 100% (4 of 4) | 100% (4 of 4) | PASS |
| `desktop/renderer/grocery/GroceryTransactionRows.tsx` | 100% (19 of 19) | 100% (19 of 19) | 100% (14 of 14) | 100% (14 of 14) | PASS |
| `desktop/renderer/grocery/OverrideStatusPanel.tsx` | 100% (6 of 6) | 100% (6 of 6) | 100% (8 of 8) | 100% (8 of 8) | PASS |
| `desktop/renderer/grocery/groceryApiAdapter.ts` | 100% (31 of 31) | 100% (31 of 31) | 100% (14 of 14) | 100% (14 of 14) | PASS |
| `desktop/renderer/grocery/groceryResults.ts` | 100% (80 of 80) | 100% (80 of 80) | 100% (74 of 74) | 100% (74 of 74) | PASS |

## Notes

- Type-only files have no executable statement and no row: `desktop/renderer/probe/probeApi.ts`, `desktop/renderer/grocery/groceryApi.ts`, and `desktop/shared/protocol/v1-grocery.ts`.
- `quicken_helper/categorization/exclusion.py` is in this comparison because DM-1 added one function to it; it was not part of the branch diff of the earlier comparison.
- No production file was excluded from measurement in this cycle; no coverage configuration file changed.
