# Per-File Coverage (loop pass 4, clean pass) - Issue 66 [P6-T4]

Timestamp: 2026-12-05T13-06
Command: `python SCRATCH/issue-66-perfile.py <24 Python files>` over `artifacts/python/coverage.json` of the [P6-T2] run (`final-qc-pytest.2026-12-05T13-00.md`), and `node SCRATCH/issue-66-perfile.cjs <6 TypeScript files>` over `artifacts/typescript/coverage/coverage-summary.json` of the [P6-T3] run (`final-qc-jest.2026-12-05T13-03.md`); each compares with the saved Phase 0 report under SCRATCH
EXIT_CODE: 0
Output Summary: 30 rows, 30 PASS, 0 FAIL (both helpers exit 0). Every new and modified production file is at 100% line and 100% branch; the thresholds are 85% line and 75% branch. No modified file drops against the Phase 0 baseline. The rows include every edited registration-point file (`quicken_helper/storage/catalog.py`, `quicken_helper/settings/model.py`, `quicken_helper/settings/validation.py`, `desktop/shared/protocol/v1-methods.ts`). Repository totals: pytest line 99.64%, branch 98.60% (Phase 0: 99.57%, 98.37%); Jest line 100%, branch 100% (Phase 0: 100%, 100%).

The counts column gives covered/total statements and covered/total branches. A file with no branch reports 100% branch.

## Python (pytest)

| File | Line | Branch | Counts | Phase 0 (line / branch) | Result |
|---|---|---|---|---|---|
| `quicken_helper/categorization/__init__.py` | 100.00% | 100.00% | 0/0, 0/0 | N/A - new file | PASS |
| `quicken_helper/categorization/normalize.py` | 100.00% | 100.00% | 11/11, 2/2 | N/A - new file | PASS |
| `quicken_helper/categorization/costing.py` | 100.00% | 100.00% | 49/49, 6/6 | N/A - new file | PASS |
| `quicken_helper/categorization/settings.py` | 100.00% | 100.00% | 145/145, 52/52 | N/A - new file | PASS |
| `quicken_helper/categorization/exclusion.py` | 100.00% | 100.00% | 54/54, 10/10 | N/A - new file | PASS |
| `quicken_helper/categorization/boundary.py` | 100.00% | 100.00% | 121/121, 48/48 | N/A - new file | PASS |
| `quicken_helper/categorization/request_builder.py` | 100.00% | 100.00% | 76/76, 8/8 | N/A - new file | PASS |
| `quicken_helper/categorization/llm_client.py` | 100.00% | 100.00% | 24/24, 0/0 | N/A - new file | PASS |
| `quicken_helper/categorization/response_parser.py` | 100.00% | 100.00% | 88/88, 26/26 | N/A - new file | PASS |
| `quicken_helper/categorization/anthropic_adapter.py` | 100.00% | 100.00% | 55/55, 18/18 | N/A - new file | PASS |
| `quicken_helper/categorization/migrations.py` | 100.00% | 100.00% | 25/25, 0/0 | N/A - new file | PASS |
| `quicken_helper/categorization/repository.py` | 100.00% | 100.00% | 105/105, 8/8 | N/A - new file | PASS |
| `quicken_helper/categorization/records.py` (recorded deviation, split of `repository.py`) | 100.00% | 100.00% | 73/73, 0/0 | N/A - new file | PASS |
| `quicken_helper/categorization/pipeline.py` | 100.00% | 100.00% | 140/140, 38/38 | N/A - new file | PASS |
| `quicken_helper/categorization/service.py` | 100.00% | 100.00% | 107/107, 16/16 | N/A - new file | PASS |
| `quicken_helper/categorization/request_round.py` (recorded deviation, split of `service.py`) | 100.00% | 100.00% | 95/95, 26/26 | N/A - new file | PASS |
| `quicken_helper/categorization/matched_items.py` (recorded deviation, split of `handlers_categorize.py`) | 100.00% | 100.00% | 50/50, 18/18 | N/A - new file | PASS |
| `quicken_helper/sidecar/handlers_categorize.py` | 100.00% | 100.00% | 127/127, 22/22 | N/A - new file | PASS |
| `quicken_helper/sidecar/payloads_categorize.py` | 100.00% | 100.00% | 46/46, 6/6 | N/A - new file | PASS |
| `quicken_helper/sidecar/dispatcher.py` | 100.00% | 100.00% | 97/97, 24/24 | 100.00% / 100.00% | PASS |
| `quicken_helper/sidecar/context.py` | 100.00% | 100.00% | 126/126, 10/10 | 100.00% / 100.00% | PASS |
| `quicken_helper/storage/catalog.py` (registration point a) | 100.00% | 100.00% | 21/21, 2/2 | 100.00% / 100.00% | PASS |
| `quicken_helper/settings/model.py` (registration point b1) | 100.00% | 100.00% | 57/57, 2/2 | 100.00% / 100.00% | PASS |
| `quicken_helper/settings/validation.py` (registration point b2) | 100.00% | 100.00% | 75/75, 14/14 | 100.00% / 100.00% | PASS |

## TypeScript (Jest)

| File | Line | Branch | Counts | Phase 0 (line / branch) | Result |
|---|---|---|---|---|---|
| `desktop/renderer/categorize/categorizeApi.ts` | 100% | 100% | 15/15, 4/4 | N/A - new file | PASS |
| `desktop/renderer/categorize/LearnedRulesList.tsx` | 100% | 100% | 21/21, 8/8 | N/A - new file | PASS |
| `desktop/renderer/categorize/CostSummary.tsx` | 100% | 100% | 16/16, 8/8 | N/A - new file | PASS |
| `desktop/renderer/categorize/CategorizeView.tsx` | 100% | 100% | 4/4, 0/0 | N/A - new file | PASS |
| `desktop/renderer/app.tsx` | 100% | 100% | 28/28, 18/18 | 100% / 100% | PASS |
| `desktop/shared/protocol/v1-methods.ts` (registration point b7) | 100% | 100% | 7/7, 0/0 | 100% / 100% | PASS |

Notes:

- `jest.config.cjs`, `pyproject.toml`, and `poetry.lock` are configuration files and are not in a coverage population. The JSON registration points (b4 to b6) are not executable.
- No production file is excluded from measurement by this change; `jest.config.cjs` gains per-file threshold entries only.
