# Merge Inventory — remediation cycle 1 (merge conflict), issue 69 [P0-T1]

Timestamp: 2026-12-06T01-04
Command: git diff --name-only --diff-filter=U; git status --porcelain (UU/AA entries); git merge-base MERGE_HEAD HEAD; git diff --name-only BASE MERGE_HEAD; git diff --name-only BASE HEAD; per-file marker Grep and wc -l (helper SCRATCH/issue-69-inventory.sh)
EXIT_CODE: 0
Output Summary:
- HEAD (reviewed feature head) 95578159b7eeb88cec78abc316e36c980af3f628; MERGE_HEAD (integration tip, carries #65) 03a3d8f185e430ecda62ae00d2297733219efd87; BASE 31e0ea028d6401993e8132d82cf971756691e0bc.
- Unmerged paths: 12, matching Finding F1 exactly (11 `UU`, 1 `AA` for `quicken_helper/orders/adapters/__init__.py`).
- Changed on both sides and auto-merged: `desktop/shared/protocol/v1-methods.ts`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/sidecar/sidecar_harness.py`.
- INT_ONLY: 93 paths (the #65 feature folder, Amazon adapter package, Amazon handler, Amazon renderer panel, Amazon contract schema and examples, `system.handshake.response.json` example, `OrdersView.tsx`, four agent-memory files, and their tests). FEAT_ONLY: 228 paths.
- No test suite was run; static tools were not run on a tree holding conflict markers.

## Unmerged paths (git status --porcelain)

| Status | Path | Marker lines | Lines |
|---|---|---|---|
| UU | .claude/agent-memory/atomic-planner/feedback_plan_design_traps.md | 3 | 24 |
| UU | desktop/renderer/merge/useSidecarTask.ts | 3 | 273 |
| UU | desktop/renderer/orders/sources.ts | 6 | 107 |
| AA | quicken_helper/orders/adapters/__init__.py | 3 | 14 |
| UU | quicken_helper/sidecar/context.py | 12 | 609 |
| UU | quicken_helper/sidecar/dispatcher.py | 3 | 302 |
| UU | tests/desktop/renderer/orders/OrdersView.test.tsx | 3 | 336 |
| UU | tests/desktop/renderer/orders/sources.test.ts | 3 | 94 |
| UU | tests/desktop/shared/ipc/channels.test.ts | 3 | 83 |
| UU | tests/desktop/shared/protocol/v1-methods.test.ts | 3 | 115 |
| UU | tests/sidecar/test_sidecar_contract.py | 12 | 640 |
| UU | tests/sidecar/test_sidecar_main.py | 3 | 395 |

## Both-sides auto-merged paths

| Path | Marker lines | Lines |
|---|---|---|
| desktop/shared/protocol/v1-methods.ts | 0 | 739 (advisory tier, at or above 700) |
| tests/desktop/contracts/protocol-v1.contract.test.ts | 0 | 663 |
| tests/sidecar/sidecar_harness.py | 0 | 518 |

## INT_ONLY (93 paths)

The full list is the output of `git diff --name-only BASE MERGE_HEAD` minus `git diff --name-only BASE HEAD`. Production and test paths outside the #65 feature folder:

- contracts/sidecar-protocol/v1/examples/orders.amazon.import.finished.json, .request.json, .response.json
- contracts/sidecar-protocol/v1/examples/system.handshake.response.json
- contracts/sidecar-protocol/v1/methods/orders.amazon.import.schema.json
- desktop/renderer/orders/OrdersView.tsx
- desktop/renderer/orders/amazon/amazonImportApi.ts, AmazonImportPanel.tsx, amazonImportState.ts
- quicken_helper/orders/adapters/amazon/__init__.py, adapter.py, charges.py, columns.py, errors.py, mapper.py, parsing.py, returns.py, source.py
- quicken_helper/sidecar/handlers_orders_amazon.py
- tests/desktop/renderer/orders/amazon/amazonImportApi.test.ts, amazonImportFixtures.ts, AmazonImportPanel.test.tsx, amazonImportState.test.ts
- tests/orders/adapters/amazon/export_builders.py, test_adapter.py, test_charges.py, test_columns.py, test_errors.py, test_mapper.py, test_parsing.py, test_returns.py, test_source.py
- tests/sidecar/test_sidecar_handlers_orders_amazon.py
- .claude/agent-memory/atomic-executor/project_bash_gate_and_fixture_naming.md, project_commenting_rule_touched_code.md; .claude/agent-memory/feature-review/MEMORY.md, project_all_in_one_epic_review_checks.md
- 59 paths under .dev/active/0065-amazon-export-adapter/

## FEAT_ONLY (228 paths)

The output of `git diff --name-only BASE HEAD` minus `git diff --name-only BASE MERGE_HEAD`: the #69 feature folder, the #69 adapters (`quicken_helper/orders/adapters/target`, `walmart`, `receipts`, `sync_history.py`), sidecar order-sync and receipt handlers, desktop shared/main/preload/renderer sync files, and their tests.

## Cited static baselines (not re-run)

- black-baseline.2026-12-05T09-09.md, ruff-baseline.2026-12-05T09-09.md, pyright-baseline.2026-12-05T09-09.md, poetry-lock-baseline.2026-12-05T09-09.md
- ts-format-baseline.2026-12-05T09-09.md, ts-lint-baseline.2026-12-05T09-09.md, ts-typecheck-baseline.2026-12-05T09-09.md, ts-arch-baseline.2026-12-05T09-09.md

## Cited Phase 0 baseline test artifacts (not re-run)

- pytest-coverage-baseline.2026-12-05T09-14.md: 2649 passed, 0 failed; repo-wide line 99.59%, branch 98.44%; `quicken_helper/sidecar/dispatcher.py` 100.00% line / 100.00% branch; `quicken_helper/sidecar/context.py` 100.00% / 100.00%.
- jest-coverage-baseline.2026-12-05T09-15.md: 70 suites, 720 tests passed; totals 100.00% line / 100.00% branch; `v1-methods.ts`, `channels.ts`, `create-bridge.ts`, `ipc-handlers.ts`, `index.ts`, `json-rpc-client.ts`, `sources.ts` each 100.00% / 100.00%.
