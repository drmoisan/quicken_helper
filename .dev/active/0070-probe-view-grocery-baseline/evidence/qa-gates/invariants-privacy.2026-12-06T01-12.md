# Invariants and privacy (P3-T5, remediation cycle 1)

Timestamp: 2026-12-06T01-12
Command: sh SCRATCH/issue-70-r1-invariants.sh (runs the commands listed below, the privacy scanner first)
EXIT_CODE: 0
Head: 11b877c7134393f2f8969738e69f1896b3809fa0
Output Summary: 15 local checks, all pass on the head above with a clean tree. `BASE` is the merge base of `origin/epic/all-in-one-helper-integration` and `HEAD` (`31e0ea028d6401993e8132d82cf971756691e0bc`). The reviewed head is `6cb664d`; its code head is `87c1687`. This artifact replaces the `float` result of `invariants-privacy.2026-12-05T23-52.md`, which recorded 0 matches; the earlier file is not edited. The CI `Privacy scan` job is pending integration CI and is not part of this task.

## Checks

| # | Check | Command | Exit code | Result |
|---|---|---|---|---|
| 1 | Privacy scanner, tree mode | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree` | 0 | PASS: `PRV001=0` to `PRV012=0`, `baselined=3 stale=0`. |
| 2 | Privacy scanner, range mode | `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base BASE --head HEAD` | 0 | PASS: `PRV001=0` to `PRV012=0`, `baselined=0 stale=0`. |
| 3 | Legacy probe unchanged | `git diff --name-only BASE...HEAD -- quicken_helper/legacy/qdx_probe.py tests/legacy/test_qdx_probe.py tests/legacy/test_qdx_probe_cli.py` | 0 | PASS: no file listed. |
| 4 | `float` token (correction a) | `grep -r -n -i --include=*.py "float" quicken_helper/grocery quicken_helper/sidecar/handlers_grocery.py quicken_helper/sidecar/payloads_grocery.py` | 0 | PASS: 6 matches, none on a money or price path; listed below. |
| 5 | No override table, working list, or backup tracked (correction d) | `git ls-files quicken_helper/grocery/data "*.overrides.json" "*grocery-price*" "*grocery-lists*" "*last-valid*" "*baseline-overrides*"` | 0 | PASS: the only tracked path is the synthetic default resource `quicken_helper/grocery/data/grocery-lists.default.json`. |
| 6 | File size (correction c) | `grep -c ""` on each `.py`, `.ts`, `.tsx` file of `git diff --name-only 6cb664d HEAD` | 0 | PASS: 25 files, 0 above 800 lines; maximum 570. Counts below. |
| 7 | `v1-methods.ts` line count | `grep -c "" desktop/shared/protocol/v1-methods.ts` | 0 | Recorded: 784 lines, unchanged in this cycle; inside the 700-line advisory tier and below the hard limit. |
| 8 | `common.schema.json` scope | `git diff --numstat BASE...HEAD -- contracts/sidecar-protocol/v1/common.schema.json` | 0 | PASS: 76 lines added, 0 removed, as in the earlier artifact; the file is unchanged in this cycle. |
| 9 | Existing method schemas unchanged | `git diff --name-status --diff-filter=MDR BASE...HEAD -- contracts/sidecar-protocol/v1/methods` | 0 | PASS: no file listed. |
| 10 | Upstream diff (correction b) | `git diff --name-only BASE...HEAD -- quicken_helper/categorization quicken_helper/orders quicken_helper/categories quicken_helper/credentials` | 0 | PASS: exactly `quicken_helper/categorization/exclusion.py` (DM-1); no file under `quicken_helper/orders/`, `quicken_helper/categories/`, or `quicken_helper/credentials/`. |
| 11 | Storage and settings edits limited | `git diff --name-only BASE...HEAD -- quicken_helper/storage quicken_helper/settings` | 0 | PASS: exactly `quicken_helper/storage/catalog.py`, `quicken_helper/settings/model.py`, `quicken_helper/settings/validation.py`. |
| 12 | No new dependency | `git diff --name-only BASE...HEAD -- pyproject.toml poetry.lock package-lock.json` and `git diff --numstat BASE...HEAD -- package.json` | 0 | PASS: the three files are unchanged; `package.json` changes one line, as in the earlier artifact. |
| 13 | Bridge unchanged | `git diff --name-only BASE...HEAD -- desktop/preload desktop/main desktop/shared/ipc` | 0 | PASS: no file listed. |
| 14 | `OrdersView.tsx` and `app.tsx` unchanged (correction d) | `git diff --name-only 6cb664d HEAD -- desktop/renderer/orders/OrdersView.tsx desktop/renderer/app.tsx` | 0 | PASS: no file listed. |
| 15 | Production files of this cycle | `git diff --name-only 6cb664d HEAD -- quicken_helper desktop` | 0 | PASS: the ten files the plan names and no other: `exclusion.py`, `analysis.py`, `bls.py`, `item_source.py`, `line_analysis.py`, `lists_store.py`, `ports.py`, `repository.py`, `groceryState.ts`, `GroceryReportView.tsx`. |

## Check 4: the `float` matches

| File and line | Kind | Money or price path |
|---|---|---|
| `quicken_helper/grocery/bls.py:69` | timeout type (`timeout: float` of the URL opener protocol) | no |
| `quicken_helper/grocery/bls.py:87` | timeout type (`timeout: float` of `open_url`) | no |
| `quicken_helper/grocery/bls.py:129` | timeout type (`timeout_seconds: float = 10.0`) | no |
| `quicken_helper/grocery/model.py:5` | docstring (states that the model holds no float) | no |
| `quicken_helper/grocery/overrides.py:141` | comment (states that a price never passes through float) | no |
| `quicken_helper/grocery/units.py:6` | docstring (states that a conversion never passes through float) | no |

Count of this run: 6, the count the reviewer reported for the reviewed head. `handlers_grocery.py` and `payloads_grocery.py` hold no match.

## Check 6: line counts of the files this cycle added or changed

| Lines | File |
|---|---|
| 570 | `tests/grocery/test_grocery_bls.py` |
| 505 | `tests/grocery/test_grocery_repository.py` |
| 491 | `quicken_helper/grocery/bls.py` |
| 487 | `quicken_helper/grocery/repository.py` |
| 481 | `quicken_helper/grocery/analysis.py` |
| 476 | `tests/desktop/renderer/grocery/GroceryReportView.test.tsx` |
| 475 | `tests/grocery/test_grocery_item_source.py` |
| 434 | `tests/desktop/renderer/grocery/groceryState.test.ts` |
| 424 | `quicken_helper/grocery/line_analysis.py` |
| 362 | `desktop/renderer/grocery/groceryState.ts` |
| 355 | `tests/grocery/test_grocery_wiring.py` |
| 263 | `quicken_helper/grocery/item_source.py` |
| 256 | `tests/grocery/test_grocery_lists_store.py` |
| 239 | `desktop/renderer/grocery/GroceryReportView.tsx` |
| 236 | `tests/grocery/grocery_fakes.py` |
| 227 | `quicken_helper/categorization/exclusion.py` |
| 226 | `quicken_helper/grocery/ports.py` |
| 217 | `tests/desktop/renderer/app.startup-busy.test.tsx` |
| 206 | `tests/categorization/test_exclusion.py` |
| 172 | `quicken_helper/grocery/lists_store.py` |
| 167 | `tests/grocery/test_grocery_analysis_reconcile.py` |
| 138 | `tests/grocery/test_grocery_wiring_judgment.py` |
| 136 | `tests/grocery/test_grocery_analysis_operations.py` |
| 88 | `tests/grocery/test_grocery_analysis_rejudge.py` |
| 77 | `tests/desktop/renderer/grocery/GroceryReportHost.test.tsx` |

Two test files are above the 500-line guidance tier (no gate fails at that tier): `test_grocery_bls.py` (570) and `test_grocery_repository.py` (505). Every production file is below 500 lines.

## Additional observations

- The scanner ran with generic rules only, because no owner pattern file is supplied locally; the owner patterns apply in the CI `Privacy scan` job (pending integration CI).
- Every value in the tests this cycle added is synthetic.
