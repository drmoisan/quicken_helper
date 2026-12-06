# Coverage comparison (P5-T5)

Timestamp: 2026-12-05T23-07
Command: comparison of `evidence/baseline/pytest-baseline.2026-12-05T13-46.md` (P0-T4) and `evidence/baseline/jest-baseline.2026-12-05T13-46.md` (P0-T5) with `evidence/qa-gates/final-qc-pytest.2026-12-05T23-06.md` (P5-T2) and `evidence/qa-gates/final-qc-jest.2026-12-05T23-07.md` (P5-T4)
EXIT_CODE: 0
Output Summary: Every row meets line >= 85% and branch >= 75% (CLAUDE.md thresholds) and no row drops against its Phase 0 figure. Python repo-wide 99.65% / 98.65% to 99.69% / 98.73% (line / branch). TypeScript repo-wide 100% on every metric before and after. Lowest per-file figure: `quicken_helper/splits/components.py` branch 95.00% (19/20).

## Python (pytest, `artifacts/python/coverage.json`)

| File | Status | Baseline line / branch | Post-change line / branch | Result |
|---|---|---|---|---|
| Repo-wide total | — | 99.65% (9182/9214) / 98.65% (2259/2290) | 99.69% (10318/10350) / 98.73% (2480/2512) | PASS (no drop) |
| `quicken_helper/sidecar/dispatcher.py` | modified | 100.00% (97/97) / 100.00% (24/24) | 100.00% (98/98) / 100.00% (24/24) | PASS (no drop) |
| `quicken_helper/sidecar/context.py` | modified | 100.00% (126/126) / 100.00% (10/10) | 100.00% (130/130) / 100.00% (10/10) | PASS (no drop) |
| `quicken_helper/storage/catalog.py` | modified | N/A - not recorded at Phase 0 | 100.00% (22/22) / 100.00% (2/2) | PASS (thresholds) |
| `quicken_helper/sidecar/handlers_review.py` | new | N/A - new file | 100.00% (123/123) / 100.00% (8/8) | PASS |
| `quicken_helper/sidecar/payloads_review.py` | new | N/A - new file | 100.00% (39/39) / 100.00% (4/4) | PASS |
| `quicken_helper/splits/__init__.py` | new | N/A - new file | 100% (0 statements) / no branch | PASS |
| `quicken_helper/splits/allocation.py` | new | N/A - new file | 100.00% (45/45) / 100.00% (16/16) | PASS |
| `quicken_helper/splits/builder.py` | new | N/A - new file | 100.00% (138/138) / 100.00% (36/36) | PASS |
| `quicken_helper/splits/components.py` | new | N/A - new file | 100.00% (58/58) / 95.00% (19/20) | PASS |
| `quicken_helper/splits/errors.py` | new | N/A - new file | 100.00% (8/8) / no branch | PASS |
| `quicken_helper/splits/fingerprint.py` | new | N/A - new file | 100.00% (25/25) / no branch | PASS |
| `quicken_helper/splits/flags.py` | new | N/A - new file | 100.00% (22/22) / no branch | PASS |
| `quicken_helper/splits/memo.py` | new | N/A - new file | 100.00% (32/32) / 100.00% (10/10) | PASS |
| `quicken_helper/splits/migrations.py` | new | N/A - new file | 100.00% (27/27) / no branch | PASS |
| `quicken_helper/splits/model.py` | new | N/A - new file | 100.00% (165/165) / 100.00% (48/48) | PASS |
| `quicken_helper/splits/reconcile.py` | new | N/A - new file | 100.00% (99/99) / 100.00% (28/28) | PASS |
| `quicken_helper/splits/repository.py` | new | N/A - new file | 100.00% (98/98) / 100.00% (12/12) | PASS |
| `quicken_helper/splits/review_records.py` | new | N/A - new file | 100.00% (79/79) / no branch | PASS |
| `quicken_helper/splits/service.py` | new | N/A - new file | 100.00% (114/114) / 100.00% (26/26) | PASS |
| `quicken_helper/splits/upstream.py` | new | N/A - new file | 100.00% (58/58) / 100.00% (14/14) | PASS |

New and changed Python statements combined: 1380 statements, 1380 covered (100%); 258 branches, 257 covered (99.6%). These figures are whole-file counts of the new and changed files; every line of those files, changed or not, is covered.

## TypeScript (Jest, `artifacts/typescript/coverage/coverage-summary.json`)

| File | Status | Baseline lines / branches | Post-change lines / branches | Result |
|---|---|---|---|---|
| Repo-wide total | — | 100% (1897/1897) / 100% (1067/1067) | 100% (2078/2078) / 100% (1156/1156) | PASS (no drop) |
| `desktop/renderer/app.tsx` | modified | 100% (28/28) / 100% (18/18) | 100% (29/29) / 100% (18/18) | PASS (no drop) |
| `desktop/renderer/merge/useSidecarTask.ts` | modified | 100% (88/88) / 100% (30/30) | 100% (88/88) / 100% (30/30) | PASS (no drop) |
| `desktop/shared/protocol/v1-methods.ts` | modified | 100% (7/7) / 100% (0/0) | 100% (8/8) / 100% (0/0) | PASS (no drop) |
| `desktop/shared/protocol/v1-review.ts` | new | N/A - new file | 100% (7/7) / 100% (0/0) | PASS |
| `desktop/renderer/review/reviewReducer.ts` | new | N/A - new file | 100% (32/32) / 100% (21/21) | PASS |
| `desktop/renderer/review/reviewFormat.ts` | new | N/A - new file | 100% (36/36) / 100% (22/22) | PASS |
| `desktop/renderer/review/ReviewView.tsx` | new | N/A - new file | 100% (67/67) / 100% (26/26) | PASS |
| `desktop/renderer/review/ReviewRow.tsx` | new | N/A - new file | 100% (23/23) / 100% (16/16) | PASS |
| `desktop/renderer/review/CategoryEditor.tsx` | new | N/A - new file | 100% (7/7) / 100% (4/4) | PASS |
| `desktop/renderer/review/TagEditor.tsx` | new | N/A - new file | 100% (7/7) / 100% (0/0) | PASS |

No production file is excluded from measurement in either language; `jest.config.cjs` only adds the `reviewProductionFiles` per-file threshold list.
