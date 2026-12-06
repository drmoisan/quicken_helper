# Invariants and privacy on the merged head (P2-T5, remediation cycle 3)

Timestamp: 2026-12-06T02-58
Command: sh SCRATCH/issue-70-r3-invariants.sh (runs the commands listed below, the privacy scanner first)
EXIT_CODE: 0
Head: 42fc23e21e5bbf79a275fd800a5b144d573bbc48 (code tree of the merged code head 8adba9c00d9fd63e0e71e2d85dd4d8fa3808bde6)
Output Summary: 17 local checks, all pass. `BASE` is the merge base of `origin/epic/all-in-one-helper-integration` and `HEAD`, which is the integration tip ed1222128dbf7eddd84ddfe135d66a0e1b672bc3. Every diff-based check compares `BASE` with `HEAD`. The tracked tree held no change when the checks ran; the only untracked files were the Phase 2 evidence files of this cycle. The CI `Privacy scan` job is pending integration CI and is not part of this task.

## Checks

| # | Check | Command | Exit code | Result |
|---|---|---|---|---|
| 1 | Privacy scanner, tree mode | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree` | 0 | PASS: `PRV001=0` to `PRV012=0`, `baselined=3 stale=0`. |
| 2 | Privacy scanner, range mode | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base BASE --head HEAD` | 0 | PASS: `PRV001=0` to `PRV012=0`, `baselined=0 stale=0`. |
| 3 | Legacy probe unchanged | `git diff --name-only BASE HEAD -- quicken_helper/legacy/qdx_probe.py tests/legacy/test_qdx_probe.py tests/legacy/test_qdx_probe_cli.py` | 0 | PASS: no file listed. |
| 4 | `float` token | `grep -r -n -i --include=*.py "float" quicken_helper/grocery quicken_helper/sidecar/handlers_grocery.py quicken_helper/sidecar/payloads_grocery.py` | 0 | PASS: the same 6 matches as in the earlier artifact, none on a money or price path (three timeout types in `bls.py`; one docstring each in `model.py` and `units.py`; one comment in `overrides.py`). |
| 5 | No override table, working list, backup, or merge leftover tracked | `git ls-files quicken_helper/grocery/data "*.overrides.json" "*grocery-price*" "*grocery-lists*" "*last-valid*" "*baseline-overrides*" "*.orig" "*.bak" "*.rej"` | 0 | PASS: the only tracked path is the synthetic default resource `quicken_helper/grocery/data/grocery-lists.default.json`. |
| 6 | File size | `grep -c ""` on every file the merge resolution touched or checked | 0 | PASS: 23 files, 0 above 800 lines; maximum 778. Counts below. No file was created under the file-size rule. |
| 7 | `v1-methods.ts` line count | part of check 6 | 0 | PASS: 778 lines, at or below 800 (795 before the merge; 745 on the integration tip). Inside the 700-line advisory tier. |
| 8 | `common.schema.json` scope | `git diff --numstat BASE HEAD -- contracts/sidecar-protocol/v1/common.schema.json` | 0 | PASS: 76 lines added, 0 removed, as in the earlier artifact. |
| 9 | Existing method schemas unchanged | `git diff --name-status --diff-filter=MDR BASE HEAD -- contracts/sidecar-protocol/v1/methods` | 0 | PASS: no file listed; this includes the method schemas of #65, #68, and #69. |
| 10 | Upstream diff | `git diff --name-only BASE HEAD -- quicken_helper/categorization quicken_helper/orders quicken_helper/splits quicken_helper/categories quicken_helper/credentials` | 0 | PASS: exactly `quicken_helper/categorization/exclusion.py` (DM-1); no file under `quicken_helper/orders/`, `quicken_helper/splits/`, `quicken_helper/categories/`, or `quicken_helper/credentials/`. |
| 11 | Storage and settings edits limited | `git diff --name-only BASE HEAD -- quicken_helper/storage quicken_helper/settings` | 0 | PASS: exactly `quicken_helper/storage/catalog.py`, `quicken_helper/settings/model.py`, `quicken_helper/settings/validation.py`. |
| 12 | No new dependency | `git diff --name-only BASE HEAD -- pyproject.toml poetry.lock package-lock.json` and `git diff --numstat BASE HEAD -- package.json` | 0 | PASS: the three files are unchanged against `BASE` (the `pypdf` dependency is the integration tip's); `package.json` changes one line, as in the earlier artifact. |
| 13 | Bridge unchanged | `git diff --name-only BASE HEAD -- desktop/preload desktop/main desktop/shared/ipc` | 0 | PASS: no file listed. |
| 14 | `OrdersView.tsx` absent; `app.tsx` holds only the probe and grocery view lines | `git diff --name-only BASE HEAD -- desktop/renderer/orders/OrdersView.tsx` and `git diff -U0 BASE HEAD -- desktop/renderer/app.tsx` | 0 | PASS: `OrdersView.tsx` is not listed. The `app.tsx` diff holds four added lines and one rewritten comment sentence: the imports of `GroceryReportHost` and `ProbeViewHost`, the elements `<ProbeViewHost />` and `<GroceryReportHost />`, and the component comment, which adds the QDX Probe and Grocery Report views to the list of the integration tip. |
| 15 | Production files of the branch diff | `git diff --name-only BASE HEAD -- quicken_helper desktop` | 0 | Recorded: 48 files, the list of the coverage comparison (44 measured files, 3 type-only files, 1 data file). |
| 16 | No conflict marker | `git grep -n -E '^(<<<<<<<\|>>>>>>>) ' -- quicken_helper desktop tests contracts jest.config.cjs .claude/agent-memory` | 1 | PASS: no match. |
| 17 | No code change after the merge commit | `git diff --name-only 8adba9c HEAD` with the feature folder and `.claude/agent-memory` excluded | 0 | PASS: no file listed, so the merged code head is the merge commit 8adba9c00d9fd63e0e71e2d85dd4d8fa3808bde6. |

## Check 6: line counts

| Lines | File |
|---|---|
| 778 | `desktop/shared/protocol/v1-methods.ts` |
| 725 | `tests/sidecar/test_sidecar_contract.py` |
| 704 | `tests/desktop/contracts/protocol-v1.contract.test.ts` |
| 626 | `quicken_helper/sidecar/context.py` |
| 535 | `tests/sidecar/sidecar_harness.py` |
| 516 | `tests/sidecar/test_sidecar_dispatcher.py` |
| 469 | `tests/sidecar/test_sidecar_context.py` |
| 392 | `tests/storage/test_storage_selection.py` |
| 391 | `tests/sidecar/test_sidecar_main.py` |
| 303 | `quicken_helper/sidecar/dispatcher.py` |
| 262 | `jest.config.cjs` |
| 250 | `tests/desktop/renderer/probe/probeApiAdapter.test.ts` |
| 207 | `tests/storage/test_storage_postgres_integration.py` |
| 147 | `tests/desktop/renderer/app.test.tsx` |
| 123 | `tests/grocery/test_grocery_migrations.py` |
| 115 | `desktop/renderer/app.tsx` |
| 112 | `tests/desktop/shared/protocol/v1-methods.test.ts` |
| 87 | `desktop/shared/protocol/v1-categorize.ts` |
| 85 | `quicken_helper/storage/catalog.py` |
| 79 | `tests/desktop/shared/ipc/channels.test.ts` |
| 78 | `tests/storage/test_storage_catalog.py` |
| 78 | `desktop/shared/protocol/v1-order-sync.ts` |
| 39 | `contracts/sidecar-protocol/v1/examples/system.handshake.response.json` |

Files in the 700-line advisory tier, at which no gate fails: `v1-methods.ts` (778), `test_sidecar_contract.py` (725), `protocol-v1.contract.test.ts` (704). Files above the 500-line guidance tier: `context.py` (626), `sidecar_harness.py` (535), `test_sidecar_dispatcher.py` (516). `v1-methods.ts` is 22 lines below the hard limit; the next step of the plan's file-size rule (`v1-orders.ts`) remains available for a later change.

## Additional observations

- The scanner ran with generic rules only, because no owner pattern file is supplied locally; the owner patterns apply in the CI `Privacy scan` job (pending integration CI).
- Range mode over `BASE` and `HEAD` covers this branch's own commits and the merge commits, and reported no finding. The one earlier commit with a session line (OD-29) is in the history of the integration branch, outside this range.
- Every value in the tests and examples this cycle touched is synthetic.
