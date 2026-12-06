# Coverage comparison with the Phase 0 baselines (P4-T6, restart pass)

Timestamp: 2026-12-05T14-57
Command: comparison of evidence/qa-gates/final-pytest.2026-12-05T14-53.md with evidence/baseline/pytest-baseline.2026-12-05T09-20.md, and of evidence/qa-gates/final-jest.2026-12-05T14-54.md with evidence/baseline/jest-baseline.2026-12-05T09-34.md
EXIT_CODE: 0
Restart reason: loop restart after the self-review comment-only fix in three Python files; figures are unchanged from the first pass.
Output Summary: No new failing test, no repo-wide drop, and no per-file drop for any modified file; every new file meets the thresholds (85% line, 75% branch, from `CLAUDE.md`). Result: PASS.

## Baseline scope note

The Phase 0 baselines were captured on the integration-branch tree before sibling #66 (categorize methods, `anthropic` dependency) was merged into the integration branch. The final gates ran on the merged head (merge of `origin/epic/all-in-one-helper-integration` into this branch). The repo-wide test counts and denominators therefore include #66 code and tests as well as #65. The comparison is judged per file for the files #65 created or modified, and repo-wide against the thresholds and the baseline percentages. The modified shared files `context.py` and `dispatcher.py` also carry #66 changes from the merge; their figures are reported as measured on the merged head.

## Python (pytest gate)

| Measure | Phase 0 baseline | Final | Result |
|---|---|---|---|
| Passed / failed | 2649 / 0 | 3173 / 0 | no new failing test |
| Repo-wide line | 99.57% (7232/7263) | 99.67% (9377/9408) | no drop, above 85% |
| Repo-wide branch | 98.37% (1806/1836) | 98.65% (2269/2300) | no drop, above 75% |
| quicken_helper/sidecar/dispatcher.py (modified) | line 100.00% (96/96), branch 100.00% (24/24) | line 100.00% (98/98), branch 100.00% (24/24) | no drop |
| quicken_helper/sidecar/context.py (modified) | line 100.00% (116/116), branch 100.00% (10/10) | line 100.00% (137/137), branch 100.00% (12/12) | no drop |

New files (no pre-change run; judged against the thresholds):

| File | Line | Branch | Result |
|---|---|---|---|
| quicken_helper/orders/adapters/__init__.py | no statements | no branches | PASS |
| quicken_helper/orders/adapters/amazon/__init__.py | no statements | no branches | PASS |
| quicken_helper/orders/adapters/amazon/adapter.py | 100.00% (121/121) | 100.00% (8/8) | PASS |
| quicken_helper/orders/adapters/amazon/charges.py | 100.00% (46/46) | 100.00% (12/12) | PASS |
| quicken_helper/orders/adapters/amazon/columns.py | 100.00% (65/65) | 95.45% (21/22) | PASS |
| quicken_helper/orders/adapters/amazon/errors.py | 100.00% (29/29) | no branches | PASS |
| quicken_helper/orders/adapters/amazon/mapper.py | 100.00% (133/133) | 100.00% (24/24) | PASS |
| quicken_helper/orders/adapters/amazon/parsing.py | 100.00% (78/78) | 100.00% (14/14) | PASS |
| quicken_helper/orders/adapters/amazon/returns.py | 100.00% (122/122) | 100.00% (42/42) | PASS |
| quicken_helper/orders/adapters/amazon/source.py | 100.00% (105/105) | 100.00% (26/26) | PASS |
| quicken_helper/sidecar/handlers_orders_amazon.py | 100.00% (38/38) | 100.00% (10/10) | PASS |

New/changed-code coverage: every statement of the eleven new Python modules is covered (737/737); one partial branch remains in `columns.py`.

## TypeScript (Jest gate)

| Measure | Phase 0 baseline | Final | Result |
|---|---|---|---|
| Suites / tests passed / failed | 70 / 720 / 0 | 78 / 768 / 0 | no new failing test |
| Repo-wide lines | 100% (1835/1835) | 100% (2000/2000) | no drop |
| Repo-wide branches | 100% (1043/1043) | 100% (1111/1111) | no drop |
| desktop/shared/protocol/v1-methods.ts (modified) | lines 100% (7/7), branches 100% (0/0) | lines 100% (7/7), branches 100% (0/0) | no drop |
| desktop/renderer/merge/useSidecarTask.ts (modified) | lines 100% (88/88), branches 100% (30/30) | lines 100% (88/88), branches 100% (30/30) | no drop |
| desktop/renderer/orders/sources.ts (modified) | lines 100% (16/16), branches 100% (8/8) | lines 100% (17/17), branches 100% (8/8) | no drop |

New files (judged against the thresholds):

| File | Lines | Branches | Result |
|---|---|---|---|
| desktop/renderer/orders/amazon/AmazonImportPanel.tsx | 100% (30/30) | 100% (8/8) | PASS |
| desktop/renderer/orders/amazon/amazonImportApi.ts | 100% (60/60) | 100% (31/31) | PASS |
| desktop/renderer/orders/amazon/amazonImportState.ts | 100% (12/12) | 100% (5/5) | PASS |
