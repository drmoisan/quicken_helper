# Coverage comparison per production file of the branch diff from BASE (P2-T4, remediation cycle 2)

Timestamp: 2026-12-06T01-52
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-70-r2-cov.py artifacts/python/coverage.json with the paths below ; node SCRATCH/issue-70-r2-jest-cov.cjs artifacts/typescript/coverage/coverage-summary.json with the paths below
EXIT_CODE: 0
Head: 1767361e4758b4af70a43ab3e8ae92c3ec20f037 (merged head; code tree of cfa66ea5143a2ffc487374c0f0ec989364c89d37)
Output Summary: 44 file rows and 2 repo-wide rows, all PASS, 0 FAIL. Every file row reads 100% for lines and for branches on the merged head. The repo-wide totals of both gates are at or above the `Phase 0 baseline`, so no coverage deviation record is written. Figures of this run come from the P2-T2 and P2-T3 runs. The earlier figures come from `coverage-comparison.2026-12-06T01-08.md`; the baseline figures come from `evidence/baseline/pytest-baseline.2026-12-05T13-53.md` and `evidence/baseline/jest-baseline.2026-12-05T13-53.md`. Thresholds: line 85%, branch 75% (`CLAUDE.md`). `BASE` is the merge base of `TIP` and `HEAD`, 337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c.

## Repo-wide

| Gate | Baseline line | This run line | Baseline branch | This run branch | Result |
|---|---|---|---|---|---|
| pytest | 99.65% (9182 of 9214) | 99.75% (12853 of 12885) | 98.65% (2259 of 2290) | 98.92% (3025 of 3058) | PASS (no drop) |
| Jest | 100% (1897 of 1897) | 100% (2629 of 2629) | 100% (1067 of 1067) | 100% (1576 of 1576) | PASS (no drop) |

The files of #65 and #68 that the `Phase 0 baseline` never measured are in these totals and are judged against the thresholds; the totals did not drop.

## Conflict-resolved files (required: no drop, or missing items only in code of the integration tip)

| File | Earlier line | This run line | Earlier branch | This run branch | Missing lines or branches | Result |
|---|---|---|---|---|---|---|
| `quicken_helper/sidecar/context.py` | 100.00% (131 of 131) | 100.00% (146 of 146) | 100.00% (10 of 10) | 100.00% (12 of 12) | none | PASS |
| `quicken_helper/sidecar/dispatcher.py` | 100.00% (99 of 99) | 100.00% (101 of 101) | 100.00% (24 of 24) | 100.00% (24 of 24) | none | PASS |
| `quicken_helper/storage/catalog.py` | 100.00% (22 of 22) | 100.00% (23 of 23) | 100.00% (2 of 2) | 100.00% (2 of 2) | none | PASS |
| `desktop/shared/protocol/v1-methods.ts` | 100% (7 of 7) | 100% (8 of 8) | 100% (0 of 0) | 100% (0 of 0) | none | PASS |
| `desktop/renderer/app.tsx` | 100% (30 of 30) | 100% (31 of 31) | 100% (18 of 18) | 100% (18 of 18) | none | PASS |

No module was created under the file-size rule. The added statements are the code the integration tip contributed to these files, and all are covered.

## Files of this branch's diff that the merge did not touch (required: no drop against the earlier comparison)

| File | Earlier line | This run line | Earlier branch | This run branch | Result |
|---|---|---|---|---|---|
| `quicken_helper/categorization/exclusion.py` | 100.00% (58 of 58) | 100.00% (58 of 58) | 100.00% (12 of 12) | 100.00% (12 of 12) | PASS |
| `quicken_helper/grocery/__init__.py` | 100.00% (0 of 0) | 100.00% (0 of 0) | 100.00% (0 of 0) | 100.00% (0 of 0) | PASS |
| `quicken_helper/grocery/analysis.py` | 100.00% (135 of 135) | 100.00% (135 of 135) | 100.00% (30 of 30) | 100.00% (30 of 30) | PASS |
| `quicken_helper/grocery/baseline.py` | 100.00% (32 of 32) | 100.00% (32 of 32) | 100.00% (10 of 10) | 100.00% (10 of 10) | PASS |
| `quicken_helper/grocery/bls.py` | 100.00% (132 of 132) | 100.00% (132 of 132) | 100.00% (36 of 36) | 100.00% (36 of 36) | PASS |
| `quicken_helper/grocery/buckets.py` | 100.00% (57 of 57) | 100.00% (57 of 57) | 100.00% (12 of 12) | 100.00% (12 of 12) | PASS |
| `quicken_helper/grocery/grocery_settings.py` | 100.00% (41 of 41) | 100.00% (41 of 41) | 100.00% (4 of 4) | 100.00% (4 of 4) | PASS |
| `quicken_helper/grocery/item_source.py` | 100.00% (61 of 61) | 100.00% (61 of 61) | 100.00% (18 of 18) | 100.00% (18 of 18) | PASS |
| `quicken_helper/grocery/judge.py` | 100.00% (91 of 91) | 100.00% (91 of 91) | 100.00% (26 of 26) | 100.00% (26 of 26) | PASS |
| `quicken_helper/grocery/line_analysis.py` | 100.00% (114 of 114) | 100.00% (114 of 114) | 100.00% (44 of 44) | 100.00% (44 of 44) | PASS |
| `quicken_helper/grocery/list_schema.py` | 100.00% (103 of 103) | 100.00% (103 of 103) | 100.00% (44 of 44) | 100.00% (44 of 44) | PASS |
| `quicken_helper/grocery/lists.py` | 100.00% (72 of 72) | 100.00% (72 of 72) | 100.00% (26 of 26) | 100.00% (26 of 26) | PASS |
| `quicken_helper/grocery/lists_store.py` | 100.00% (48 of 48) | 100.00% (48 of 48) | 100.00% (6 of 6) | 100.00% (6 of 6) | PASS |
| `quicken_helper/grocery/migrations.py` | 100.00% (30 of 30) | 100.00% (30 of 30) | 100.00% (0 of 0) | 100.00% (0 of 0) | PASS |
| `quicken_helper/grocery/model.py` | 100.00% (175 of 175) | 100.00% (175 of 175) | 100.00% (8 of 8) | 100.00% (8 of 8) | PASS |
| `quicken_helper/grocery/normalize.py` | 100.00% (43 of 43) | 100.00% (43 of 43) | 100.00% (22 of 22) | 100.00% (22 of 22) | PASS |
| `quicken_helper/grocery/overrides.py` | 100.00% (99 of 99) | 100.00% (99 of 99) | 100.00% (36 of 36) | 100.00% (36 of 36) | PASS |
| `quicken_helper/grocery/ports.py` | 100.00% (26 of 26) | 100.00% (26 of 26) | 100.00% (0 of 0) | 100.00% (0 of 0) | PASS |
| `quicken_helper/grocery/report.py` | 100.00% (70 of 70) | 100.00% (70 of 70) | 100.00% (12 of 12) | 100.00% (12 of 12) | PASS |
| `quicken_helper/grocery/repository.py` | 100.00% (95 of 95) | 100.00% (95 of 95) | 100.00% (10 of 10) | 100.00% (10 of 10) | PASS |
| `quicken_helper/grocery/units.py` | 100.00% (75 of 75) | 100.00% (75 of 75) | 100.00% (20 of 20) | 100.00% (20 of 20) | PASS |
| `quicken_helper/grocery/wiring.py` | 100.00% (73 of 73) | 100.00% (73 of 73) | 100.00% (2 of 2) | 100.00% (2 of 2) | PASS |
| `quicken_helper/settings/model.py` | 100.00% (62 of 62) | 100.00% (62 of 62) | 100.00% (2 of 2) | 100.00% (2 of 2) | PASS |
| `quicken_helper/settings/validation.py` | 100.00% (81 of 81) | 100.00% (81 of 81) | 100.00% (14 of 14) | 100.00% (14 of 14) | PASS |
| `quicken_helper/sidecar/handlers_grocery.py` | 100.00% (81 of 81) | 100.00% (81 of 81) | 100.00% (8 of 8) | 100.00% (8 of 8) | PASS |
| `quicken_helper/sidecar/handlers_probe.py` | 100.00% (37 of 37) | 100.00% (37 of 37) | 100.00% (6 of 6) | 100.00% (6 of 6) | PASS |
| `quicken_helper/sidecar/payloads_grocery.py` | 100.00% (73 of 73) | 100.00% (73 of 73) | 100.00% (4 of 4) | 100.00% (4 of 4) | PASS |
| `desktop/renderer/probe/ProbeView.tsx` | 100% (57 of 57) | 100% (57 of 57) | 100% (40 of 40) | 100% (40 of 40) | PASS |
| `desktop/renderer/probe/ProbeViewHost.tsx` | 100% (8 of 8) | 100% (8 of 8) | 100% (4 of 4) | 100% (4 of 4) | PASS |
| `desktop/renderer/probe/probeApiAdapter.ts` | 100% (26 of 26) | 100% (26 of 26) | 100% (12 of 12) | 100% (12 of 12) | PASS |
| `desktop/renderer/probe/probeParams.ts` | 100% (28 of 28) | 100% (28 of 28) | 100% (26 of 26) | 100% (26 of 26) | PASS |
| `desktop/renderer/probe/probeState.ts` | 100% (72 of 72) | 100% (72 of 72) | 100% (77 of 77) | 100% (77 of 77) | PASS |
| `desktop/renderer/grocery/GroceryReportHost.tsx` | 100% (8 of 8) | 100% (8 of 8) | 100% (4 of 4) | 100% (4 of 4) | PASS |
| `desktop/renderer/grocery/GroceryReportView.tsx` | 100% (54 of 54) | 100% (54 of 54) | 100% (41 of 41) | 100% (41 of 41) | PASS |
| `desktop/renderer/grocery/GroceryTransactionRows.tsx` | 100% (19 of 19) | 100% (19 of 19) | 100% (14 of 14) | 100% (14 of 14) | PASS |
| `desktop/renderer/grocery/OverrideStatusPanel.tsx` | 100% (6 of 6) | 100% (6 of 6) | 100% (8 of 8) | 100% (8 of 8) | PASS |
| `desktop/renderer/grocery/groceryApiAdapter.ts` | 100% (31 of 31) | 100% (31 of 31) | 100% (14 of 14) | 100% (14 of 14) | PASS |
| `desktop/renderer/grocery/groceryResults.ts` | 100% (80 of 80) | 100% (80 of 80) | 100% (74 of 74) | 100% (74 of 74) | PASS |
| `desktop/renderer/grocery/groceryState.ts` | 100% (57 of 57) | 100% (57 of 57) | 100% (62 of 62) | 100% (62 of 62) | PASS |

## Notes

- Type-only files have no executable statement and no row: `desktop/renderer/probe/probeApi.ts`, `desktop/renderer/grocery/groceryApi.ts`, and `desktop/shared/protocol/v1-grocery.ts`. `quicken_helper/grocery/data/grocery-lists.default.json` is a data file.
- The file list is `git diff --name-only` of `BASE` and `HEAD` under `quicken_helper/`, `desktop/`, and `scripts/`.
- No production file was excluded from measurement; `jest.config.cjs` keeps every threshold entry of both sides.
- Files outside the branch diff below 100% on the merged head (all above the thresholds, none in this branch's diff): two files of the integration tip, `quicken_helper/orders/adapters/amazon/columns.py` (branches 95.45%) and `quicken_helper/splits/components.py` (branches 95.00%), and legacy files that the `Phase 0 baseline` already measured.
