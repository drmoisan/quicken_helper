# Coverage comparison (confirmation pass, integration sync)

Timestamp: 2026-12-06T01-00
Command: comparison of `evidence/baseline/pytest-baseline.2026-12-05T13-46.md`, `evidence/baseline/jest-baseline.2026-12-05T13-46.md`, and `evidence/qa-gates/coverage-comparison.2026-12-06T00-36.md` with `evidence/qa-gates/final-qc-pytest.2026-12-06T01-00.md` and `evidence/qa-gates/final-qc-jest.2026-12-06T01-00.md`
EXIT_CODE: 0
Head: 4b341e2b78acc6230150ad71a606f770ee682088
Pass type: confirmation
Tier: CURRENT
Restart reason: none
Trigger files: none
Output Summary: Every row meets line >= 85% and branch >= 75% (CLAUDE.md thresholds) and no row drops against its Phase 0 figure or against the previous confirmation pass (head 35b390b). Python repo-wide 99.65% / 98.65% (Phase 0) and 99.69% / 98.73% (previous pass) to 99.71% / 98.76% (line / branch). TypeScript repo-wide 100% on every metric throughout. Lowest per-file figure: `quicken_helper/splits/components.py` branch 95.00% (19/20), unchanged. The only figure changes against the previous pass are in the two Python files touched by the conflict resolution, which gained the #65 code and stay at 100%.

## Python (pytest, `artifacts/python/coverage.json`)

| File | Status | Phase 0 line / branch | Previous pass line / branch | This pass line / branch | Result |
|---|---|---|---|---|---|
| Repo-wide total | — | 99.65% (9182/9214) / 98.65% (2259/2290) | 99.69% (10318/10350) / 98.73% (2480/2512) | 99.71% (11067/11099) / 98.76% (2639/2672) | PASS (no drop) |
| `quicken_helper/sidecar/dispatcher.py` | modified, conflict resolved | 100.00% (97/97) / 100.00% (24/24) | 100.00% (98/98) / 100.00% (24/24) | 100.00% (99/99) / 100.00% (24/24) | PASS (no drop) |
| `quicken_helper/sidecar/context.py` | modified, conflict resolved | 100.00% (126/126) / 100.00% (10/10) | 100.00% (130/130) / 100.00% (10/10) | 100.00% (141/141) / 100.00% (12/12) | PASS (no drop) |
| `quicken_helper/storage/catalog.py` | modified | N/A - not recorded at Phase 0 | 100.00% (22/22) / 100.00% (2/2) | 100.00% (22/22) / 100.00% (2/2) | PASS (thresholds) |
| `quicken_helper/sidecar/handlers_review.py` | new | N/A - new file | 100.00% (123/123) / 100.00% (8/8) | 100.00% (123/123) / 100.00% (8/8) | PASS |
| `quicken_helper/sidecar/payloads_review.py` | new | N/A - new file | 100.00% (39/39) / 100.00% (4/4) | 100.00% (39/39) / 100.00% (4/4) | PASS |
| `quicken_helper/splits/__init__.py` | new | N/A - new file | 0 statements | 0 statements | PASS |
| `quicken_helper/splits/allocation.py` | new | N/A - new file | 100.00% (45/45) / 100.00% (16/16) | 100.00% (45/45) / 100.00% (16/16) | PASS |
| `quicken_helper/splits/builder.py` | new | N/A - new file | 100.00% (138/138) / 100.00% (36/36) | 100.00% (138/138) / 100.00% (36/36) | PASS |
| `quicken_helper/splits/components.py` | new | N/A - new file | 100.00% (58/58) / 95.00% (19/20) | 100.00% (58/58) / 95.00% (19/20) | PASS |
| `quicken_helper/splits/errors.py` | new | N/A - new file | 100.00% (8/8) / no branch | 100.00% (8/8) / no branch | PASS |
| `quicken_helper/splits/fingerprint.py` | new | N/A - new file | 100.00% (25/25) / no branch | 100.00% (25/25) / no branch | PASS |
| `quicken_helper/splits/flags.py` | new | N/A - new file | 100.00% (22/22) / no branch | 100.00% (22/22) / no branch | PASS |
| `quicken_helper/splits/memo.py` | new | N/A - new file | 100.00% (32/32) / 100.00% (10/10) | 100.00% (32/32) / 100.00% (10/10) | PASS |
| `quicken_helper/splits/migrations.py` | new | N/A - new file | 100.00% (27/27) / no branch | 100.00% (27/27) / no branch | PASS |
| `quicken_helper/splits/model.py` | new | N/A - new file | 100.00% (165/165) / 100.00% (48/48) | 100.00% (165/165) / 100.00% (48/48) | PASS |
| `quicken_helper/splits/reconcile.py` | new | N/A - new file | 100.00% (99/99) / 100.00% (28/28) | 100.00% (99/99) / 100.00% (28/28) | PASS |
| `quicken_helper/splits/repository.py` | new | N/A - new file | 100.00% (98/98) / 100.00% (12/12) | 100.00% (98/98) / 100.00% (12/12) | PASS |
| `quicken_helper/splits/review_records.py` | new | N/A - new file | 100.00% (79/79) / no branch | 100.00% (79/79) / no branch | PASS |
| `quicken_helper/splits/service.py` | new | N/A - new file | 100.00% (114/114) / 100.00% (26/26) | 100.00% (114/114) / 100.00% (26/26) | PASS |
| `quicken_helper/splits/upstream.py` | new | N/A - new file | 100.00% (58/58) / 100.00% (14/14) | 100.00% (58/58) / 100.00% (14/14) | PASS |

## TypeScript (Jest, `artifacts/typescript/coverage/coverage-summary.json`)

| File | Status | Phase 0 lines / branches | Previous pass lines / branches | This pass lines / branches | Result |
|---|---|---|---|---|---|
| Repo-wide total | — | 100% (1897/1897) / 100% (1067/1067) | 100% (2078/2078) / 100% (1156/1156) | 100% (2181/2181) / 100% (1200/1200) | PASS (no drop) |
| `desktop/renderer/merge/useSidecarTask.ts` | modified, conflict resolved | 100% (88/88) / 100% (30/30) | 100% (88/88) / 100% (30/30) | 100% (88/88) / 100% (30/30) | PASS (no drop) |
| `desktop/renderer/app.tsx` | modified | 100% (28/28) / 100% (18/18) | 100% (29/29) / 100% (18/18) | 100% (29/29) / 100% (18/18) | PASS (no drop) |
| `desktop/shared/protocol/v1-methods.ts` | modified | 100% (7/7) / 100% (0/0) | 100% (8/8) / 100% (0/0) | 100% (8/8) / 100% (0/0) | PASS (no drop) |
| `desktop/shared/protocol/v1-review.ts` | new | N/A - new file | 100% (7/7) / 100% (0/0) | 100% (7/7) / 100% (0/0) | PASS |
| `desktop/renderer/review/reviewReducer.ts` | new | N/A - new file | 100% (32/32) / 100% (21/21) | 100% (32/32) / 100% (21/21) | PASS |
| `desktop/renderer/review/reviewFormat.ts` | new | N/A - new file | 100% (36/36) / 100% (22/22) | 100% (36/36) / 100% (22/22) | PASS |
| `desktop/renderer/review/ReviewView.tsx` | new | N/A - new file | 100% (67/67) / 100% (26/26) | 100% (67/67) / 100% (26/26) | PASS |
| `desktop/renderer/review/ReviewRow.tsx` | new | N/A - new file | 100% (23/23) / 100% (16/16) | 100% (23/23) / 100% (16/16) | PASS |
| `desktop/renderer/review/CategoryEditor.tsx` | new | N/A - new file | 100% (7/7) / 100% (4/4) | 100% (7/7) / 100% (4/4) | PASS |
| `desktop/renderer/review/TagEditor.tsx` | new | N/A - new file | 100% (7/7) / 100% (0/0) | 100% (7/7) / 100% (0/0) | PASS |

No production file is excluded from measurement in either language. The conflicted test files (`tests/sidecar/test_sidecar_contract.py`, `tests/sidecar/test_sidecar_main.py`, `tests/desktop/shared/ipc/channels.test.ts`, `tests/desktop/shared/protocol/v1-methods.test.ts`) are outside the coverage denominator and passed in both gates.
