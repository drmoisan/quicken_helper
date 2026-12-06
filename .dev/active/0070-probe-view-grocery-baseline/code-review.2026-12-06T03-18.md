# Code Review: Probe View and Grocery Baseline (#70)

---

**Review Date:** 2026-12-06
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0070-probe-view-grocery-baseline`
**Base Branch:** `origin/epic/all-in-one-helper-integration` (merge base `ed1222128dbf7eddd84ddfe135d66a0e1b672bc3`, the integration tip)
**Head Branch:** `feature/probe-view-grocery-baseline-70-exec-r2` at `7e660aad03a5cb4456487923e56fe76fc5ec5b15` (merged code head `8adba9c00d9fd63e0e71e2d85dd4d8fa3808bde6`; the three later commits add feature-folder evidence, review artifacts, and one reviewer-memory paragraph only)
**Review Type:** Delta re-audit (R6, concurrent review mode) of `f634de2..7e660aa` after the PASS at `f634de2b8798628961c84d407ef938e3224e48b6`; the findings of the re-audit (R5) after remediation cycle 3 (merge of the integration tip with #65, #68, and #69) are carried

---

## Executive Summary

The branch adds epic #62 child 8: the `probe.run` sidecar method with the QDX Probe view, the `quicken_helper/grocery/` package, five `grocery.*` sidecar methods with schemas and examples, five further `grocery` settings, and the Grocery Report view. The diff from the merge base is 306 files (32622 insertions, 169 deletions); 30 Python and 17 TypeScript files are production code. Since the full review at head `2b84df6` (`code-review.2026-12-06T02-10.md`) and the delta review at `548cc8f`, the only code change is the merge commit `8adba9c`, which brings the integration tip with the Target and Walmart order sync and the receipt import of #69. That merge was reviewed in full at `f634de2` (`code-review.2026-12-06T03-12.md`, PASS). The delta of this review, `f634de2..7e660aa`, is one commit that adds the three review artifacts of that PASS and one paragraph of reviewer memory; it changes no code, test, configuration, contract, or workflow file.

Evidence reviewed: the final-QC artifacts at 2026-12-06T02-52 and T02-53, `coverage-comparison.2026-12-06T02-58.md`, `invariants-privacy.2026-12-06T02-58.md`, `local-final-qc.2026-12-06T02-59.md`, the cycle 3 inputs and plan, the PR context summary (refreshed at `f634de2`, one Markdown-only commit behind the reviewed head; `git diff` supplies the delta), and direct inspection of the merged files. In the review at `f634de2` the reviewer compared every file that differs from both merge parents with each parent, derived the count pins from the merged tree, re-read both coverage reports, and ran the Python and Jest selections of the merged registrations through the launcher. In this delta review the reviewer listed and read the delta, confirmed that `8adba9c..7e660aa` holds no path outside the feature folder and the agent-memory folder, checked the commit messages, and ran the privacy scanner in range mode over the delta and over the full branch range; no test was run again.

The merge kept every registration, dispatcher entry, catalog entry, method name, threshold entry, and test of #65, #68, #69, and #70. No blocking finding was found.

**What changed since the previous review:**
Since the PASS at `f634de2`: four Markdown files (three added review artifacts and one reviewer-memory paragraph); no code. The entries below describe the change that the review at `f634de2` covered and are carried: the merged union in `quicken_helper/sidecar/dispatcher.py`, `quicken_helper/sidecar/context.py`, `quicken_helper/storage/catalog.py`, `desktop/shared/protocol/v1-methods.ts`, `jest.config.cjs`, eleven test files, and three agent-memory files. `tests/desktop/renderer/probe/probeApiAdapter.test.ts` gained two members in its bridge fake for the #69 bridge type. No production logic of this branch or of another feature changed.

**Top 3 risks:**
1. The sidecar runs one task at a time. The #69 start-up sync submits through a retry window of five requests two seconds apart, and the #70 analysis starts at application start. A long analysis can exhaust that window (Medium, epic hand-off; not a defect of either child against its own spec).
2. Three checks have no local equivalent and first run on the integration pull request: `Privacy scan` with owner patterns, `Desktop packaging smoke`, and `Postgres integration (Linux)` with the merged six-provider tuple.
3. `desktop/shared/protocol/v1-methods.ts` has 778 logical lines; further methods bring it to the 800-line hard limit unless another type group moves out (Warning).

**PR readiness recommendation:** **Ready** — no blocking finding; non-blocking notes and pending integration CI only.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Medium | `desktop/main/retailers/submit-queue.ts` (#69), `desktop/renderer/grocery/groceryState.ts` (#70) | `requestTask` (`SUBMIT_MAX_ATTEMPTS` 5, `SUBMIT_RETRY_INTERVAL_MS` 2000); reducer phases `opening` and `waiting` | Non-blocking, epic hand-off, by inspection only. Both features start work at application start, and the sidecar answers -32007 to every other method while one task runs. The grocery view waits without an error when another task runs. The #69 submit gives up after about eight seconds of busy answers and reports `sidecar_unavailable`; a retailer panel that re-reads `orders.sync.status` on its return to `idle` while the analysis runs shows "The sync status is unavailable while another task runs." The case needs a retailer with an earlier successful sync, `grocery.analysis_enabled` on, and an analysis that is still running when the capture ends. The same holds for any long task (`categorize.run`, `probe.run`), so it is not specific to this child. | At the epic level, decide one rule for start-up tasks: for example, let the submit queue wait for `task.finished` as the grocery view does, or start the analysis after the start-up sync settles. | FR-33 requires the analysis on open, and the #69 controller rules define the retry limit; each child meets its own spec, and the interaction exists only on the merged tree. | Inspection of `submit-queue.ts`, `startup-sync.ts`, `useRetailerSync.ts` (lines 97-110, 126-149), `groceryState.ts`; not reproduced in a running application |
| Minor | `.dev/active/0070-probe-view-grocery-baseline/evidence/qa-gates/final-qc-jest.2026-12-06T02-53.md` | section `Start-up busy re-run`, second bullet (repeated in a comment of `tests/desktop/renderer/app.test.tsx`, lines 72-74) | Non-blocking. The artifact states that the retailer panels read their status "not through a sidecar request at mount". `useRetailerSync` calls `refresh()` in its mount effect, which invokes `orders.sync.status` through the bridge. The conclusion of the section still holds: the panels mount inside the Orders view, their reads arrive before the grocery reads, and `no view shows a busy error after start-up` asserts an empty busy list over every request of the merged `App` (reviewer launcher run: passed). | Correct the sentence in the next evidence artifact that restates it, and the test comment in a later change. | Evidence statements should match the code; the gate result does not depend on the sentence. | `desktop/renderer/orders/retailer-sync/useRetailerSync.ts` lines 126-135 |
| Minor | `quicken_helper/grocery/analysis.py` | `GroceryAnalysisService.run` | Carried, non-blocking. Cancellation is checked only when storing begins, after every judgment request and price lookup. | Call `check_cancelled` per order in the analysis loop. | The task blocks every other sidecar method while it runs, which now includes the #69 submit. | Inspection (unchanged since `2b84df6`) |
| Minor | `quicken_helper/categorization/exclusion.py` | comment above `_CONSTRUCTION_TOKEN`; `EligibleItem.__post_init__` | Carried, non-blocking. The comment and the `TypeError` text name `classify_item` as the only constructor. | Name both constructors in a later change. | Comments should match the behavior after DM-1. | Inspection (unchanged) |
| Minor | `quicken_helper/grocery/analysis.py`, `quicken_helper/grocery/repository.py` | `_transactions_to_store`; `store_transaction` | Carried, non-blocking, by inspection only: a bounded run over a transaction key whose items span a range bound removes the out-of-range rows until the next unbounded run. The view sends only unbounded runs. | State the case in the `run` docstring, or compare row keys only for in-range orders. | The `grocery.analysis.run` method accepts a range. | Inspection (unchanged) |
| Minor | `quicken_helper/sidecar/payloads_grocery.py`, `desktop/renderer/grocery/GroceryTransactionRows.tsx` | report item serializer; `ItemRow` | Carried, non-blocking. The stored BLS period is not part of the report item. | Add it in a later change if the owner wants it shown. | FR-27 lists no period. | Inspection (unchanged) |
| Info | `quicken_helper/grocery/line_analysis.py`, `quicken_helper/grocery/judge.py` | `_reusable_lines`; `ClaudeGroceryJudge.judge` | Carried. A low-confidence `Judgment` line is judged again by every run, one request per item at each application start. | Consider a retry limit or grouping if the cost summary shows repeated requests. | Start-up duration grows with the number of unsure items, which lengthens the window of the Medium finding above. | Inspection |
| Info | `quicken_helper/categorization/exclusion.py`, `quicken_helper/grocery/item_source.py` | `eligible_from_stored_result`; `_eligibility` | Carried. Without a loaded QIF the handle rests on the stored categorizer result until the next categorization run. | None. | The premise is stated in the function docstring. | Inspection |
| Info | `CLAUDE.md` | `## Architecture` | Carried. The architecture list does not name the `grocery` package. | Add the package line on the integration branch. | Standing instructions should list every application package. | Inspection |
| Info | `desktop/renderer/grocery/groceryState.ts` | `correction_done` | Carried. After a correction the view neither refreshes the report nor starts an analysis. | None required by FR-33. | The user sees the old classification until the application restarts. | Inspection |
| Info | `contracts/sidecar-protocol/v1/examples/system.handshake.response.json` | `methods` | The example lists 29 of the 57 method names (sorted, all valid stems); it holds no `orders.sync.*`, `review.*`, `categories.*`, or `settings.*` name. The file equals the pre-merge branch version, and the integration tip's list is a subset of it, so the merge dropped nothing. | None for this child; the epic can complete the example. | The handshake result itself is tested against `D3_METHODS`, which equals the 57 schema stems. | Reviewer script over the example and the schema folder |
| Warning | `desktop/shared/protocol/v1-methods.ts` | whole file | 778 logical lines, in the 700-line advisory tier and below the 800-line hard limit (795 before the merge; the merged file takes the integration tip's `v1-categorize.ts` and `v1-order-sync.ts`). | Move the `OrdersMatch*` declarations to a sibling type-only module before the next method is added, as the cycle 3 plan names. | `## File Size Limit` of `.claude/rules/general-code-change.md`: advisory tier, no gate fails. | Reviewer logical line count |
| Warning | `tests/sidecar/test_sidecar_contract.py` | whole file | 725 logical lines, in the 700-line advisory tier (604 before the merge). | Move the grocery session steps to a sibling test module in a later change. | Same rule; advisory tier. | Reviewer logical line count |
| Warning | `tests/desktop/contracts/protocol-v1.contract.test.ts` | whole file | 704 logical lines, in the 700-line advisory tier (692 before the merge). | Move further method fixtures to sibling fixture modules, as `grocery-fixtures.ts` and `order-sync-fixtures.ts` do. | Same rule; advisory tier. | Reviewer logical line count |

No Blocker and no blocking Major finding. One Medium epic hand-off, five Minor findings, five Info notes, and three file-size Warnings, all non-blocking.

---

## Delta Audit (`f634de2..7e660aa`)

| Check | Result | Evidence |
|---|---|---|
| Files in the delta | 4, all `.md`: `policy-audit.2026-12-06T03-12.md`, `code-review.2026-12-06T03-12.md`, `feature-audit.2026-12-06T03-12.md` (added; 462, 179, and 186 lines) and `.claude/agent-memory/feature-review/project_all_in_one_epic_review_checks.md` (2 lines added, 0 removed) | `git diff --stat f634de2 7e660aa`, `git diff --name-status f634de2 7e660aa` |
| Code, test, configuration, contract, or workflow file in the delta | none; no covered file for the file-size policy, so the line counts of the review at `f634de2` hold | reviewer script over the name-status list |
| Personal or financial data | none found: the artifacts hold file paths, counts, coverage figures, and test names; the memory paragraph holds review method notes, four derived counts, and one file line count | reading of the memory diff; privacy scanner range mode over `f634de2..7e660aa`: PRV001 to PRV012 all 0, exit 0 (generic rules; owner patterns apply in CI) |
| Session line | none: the commit message of `7e660aa` holds no `Claude-Session` line and no session link and ends with one `Co-Authored-By` line; the added file content holds the string `Claude-Session` only where the artifacts describe the trailer check, with no link | `git log -1 --format=%B 7e660aa`; pattern search over the delta diff |
| Commit identity | author and committer use a GitHub noreply address | `git cat-file -p 7e660aa` |
| Tone of the added text | neutral and factual | reading |

Observation (Info, non-blocking): four lines of `policy-audit.2026-12-06T03-12.md` end with two spaces (Markdown line breaks of the template header and footer), which `git diff --check` reports. They are template formatting and no gate reads them.

The delta produces no finding. Every row of the Findings Table above is carried from the review at `f634de2` unchanged, because the files they name are byte-identical at `7e660aa`.

## Merge Resolution Audit (cycle 3)

Carried from the review at `f634de2`; the merge commit and every file named below are unchanged by the delta.

The merge commit `8adba9c` has the parents `6877160` (pre-merge branch head) and `ed12221` (integration tip). 22 files differ from both parents. Each was compared with each parent; a dropped registration or test would appear as a removed line against one of them.

| File | Added / removed against the branch parent `6877160` | Added / removed against the tip `ed12221` | Removed lines |
|---|---|---|---|
| `quicken_helper/sidecar/dispatcher.py` | 11 / 5 | 11 / 5 | the module docstring sentence that lists the served methods and the `_handlers` attribute line, rewritten to the count 57 and both sides' families; the busy sentence is kept |
| `quicken_helper/sidecar/context.py` (auto-merged) | 40 / 0 | 14 / 0 | none |
| `quicken_helper/storage/catalog.py` | 4 / 0 | 2 / 0 | none |
| `desktop/shared/protocol/v1-methods.ts` | 65 / 82 | 35 / 2 | against the branch: the declarations `CategorizeTokenUsage` to `CategorizeRunFinishedResult`, which the merged file imports from the tip's `v1-categorize.ts`; against the tip: the two `grocery` settings type lines, replaced by the `v1-grocery` types of this branch |
| `jest.config.cjs` (auto-merged) | 28 / 0 | 26 / 0 | none |
| `tests/desktop/contracts/protocol-v1.contract.test.ts` | 16 / 4 | 40 / 1 | against the branch: the allowlist test, replaced by the tip's stricter form (main-only set, length `METHOD_NAMES.length - 5`, and the five names); against the tip: one settings fixture line, widened to the five grocery settings |
| `tests/desktop/renderer/app.test.tsx` | 12 / 2 | 32 / 7 | one import line and one comment (branch); the listener count pins 2 and their comments (tip), replaced by 4 |
| `tests/desktop/renderer/probe/probeApiAdapter.test.ts` | 2 / 0 | 250 / 0 | none |
| `tests/desktop/shared/ipc/channels.test.ts` | 11 / 2 | 1 / 1 | the allowlist length pin (48 and 46, now 52) and the rejected-method result list, widened by the two main-only sync methods |
| `tests/desktop/shared/protocol/v1-methods.test.ts` (auto-merged) | 13 / 2 | 2 / 2 | the test title and the `expectedCount` pin (51, now 57) |
| `tests/grocery/test_grocery_migrations.py` | 3 / 3 | 123 / 0 | the provider position pin (4, now 5) and its comment |
| `tests/sidecar/sidecar_harness.py` | 7 / 1 | 16 / 1 | the comment above `D3_METHODS` |
| `tests/sidecar/test_sidecar_context.py` | 39 / 0 | 34 / 0 | none |
| `tests/sidecar/test_sidecar_contract.py` | 126 / 5 | 96 / 4 | the schema-file count pin (57, now 63), three docstrings that name a count, and one import line, widened |
| `tests/sidecar/test_sidecar_dispatcher.py` | 1 / 1 | 1 / 1 | one docstring that names the count |
| `tests/sidecar/test_sidecar_main.py` | 1 / 1 | 1 / 1 | the sidecar module count pin (23 and 24, now 27) |
| `tests/storage/test_storage_catalog.py` | 5 / 2 | 4 / 1 | two docstrings that name the providers |
| `tests/storage/test_storage_postgres_integration.py`, `tests/storage/test_storage_selection.py` (auto-merged) | 2 / 0 and 1 / 0 | 2 / 0 and 1 / 0 | none |
| three agent-memory files | 5 / 0, 1 / 0, 2 / 0 | 4 / 0, 2 / 0, 4 / 0 | none |

Pins against the merged tree (reviewer derivation):

| Pin | Integration tip | Pre-merge branch | Merged | Derived value |
|---|---|---|---|---|
| `METHOD_NAMES` count (`expectedCount`) | 51 | 51 | 57 | 57 files under `contracts/sidecar-protocol/v1/methods/`; 50 names in `methodNameRecord` plus 7 in `REVIEW_METHOD_NAME_RECORD`, equal to the schema stems |
| Renderer allowlist length (`channels.test.ts`) | 46 | 48 | 52 | 57 minus the 5 entries of `MAIN_ONLY_METHODS` |
| Schema-file count (`test_contract_completeness`) | 57 | 57 | 63 | 63 `*.schema.json` files under `contracts/sidecar-protocol/v1/` |
| Sidecar module count (`test_sidecar_main.py`) | 24 | 23 | 27 | 27 `*.py` files in `quicken_helper/sidecar/` |
| Status listener count (`app.test.tsx`) | 2 | 4 | 4 | the retailer panels subscribe through `onRetailerSyncStatus`, not through a status listener |
| Grocery provider position (`MIGRATION_PROVIDERS`) | absent | index 4 | index 5 | core, orders, categorization, splits, `orders.adapters.sync_history_migrations`, grocery |

The `METHOD_NAMES` and schema-file pins held the same number on both parents for different sets, so they merged without a conflict to a wrong value; the plan's derivation task corrected them. The dispatcher spreads 12 handler tables, with `ORDER_SYNC_HANDLERS` and `RECEIPT_HANDLERS` of #69 in the tip's position and `PROBE_HANDLERS` and `GROCERY_HANDLERS` last. `D3_METHODS` holds the six `orders.receipts.import` and `orders.sync.*` names in sorted position. The contract test spreads `orderSyncFixtures`. `jest.config.cjs` keeps `retailerSyncProductionFiles` (22 files), `reviewProductionFiles`, `probeViewProductionFiles`, and `groceryViewProductionFiles`, each spread once. The reviewer's launcher runs of these test files pass (1003 pytest tests and 154 Jest tests in the selections).

Merged code of other features changed only as far as the union requires: against the integration tip, the diff of the production files of other features holds this branch's imports, table entries, fields, type entries, and the docstring count, and no changed statement of #65, #68, or #69.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- `MIGRATION_PROVIDERS` keeps the integration tip's order and appends the grocery provider, and `test_grocery_migration_changes_no_other_table` derives its registry from the five providers before it.
- `SidecarServices` holds the fields of both sides once each; the auto-merge of `context.py` needed no correction.

#### Typing and API notes

- No `Any`, no `# type: ignore`, and no new suppression in the merged lines. No protocol schema changed in this cycle; `CONTROL_METHODS` is unchanged.

#### Error handling and logging

- Unchanged since the previous review.

### TypeScript implementation audit

#### What changed well

- The merged `v1-methods.ts` imports the categorize declarations from the integration tip's type-only module instead of keeping a second copy, which also brings the file from 795 to 778 lines.
- `MethodMap` and `methodNameRecord` stay sorted, with the `...REVIEW_METHOD_NAME_RECORD` spread in its position.

#### Type safety and maintainability

- No `any`, `eslint-disable`, or `@ts-` directive in the merged lines; dependency-cruiser reports no violation over 122 modules.

#### Error handling and logging

- Unchanged since the previous review. The grocery view treats a busy answer to the analysis start as a wait, also when the running task is a #69 submit.

---

## Test Quality Audit

4343 pytest tests and 1265 Jest tests pass in the final full runs on the merged code tree, and every changed production file is at 100% line and branch coverage. The number of tests can only have grown through the merge: no test definition is among the removed lines against either parent, apart from the two renamed titles.

### Reviewed test and QA artifacts

- `tests/sidecar/sidecar_harness.py`, `test_sidecar_contract.py`, `test_sidecar_context.py`, `test_sidecar_dispatcher.py`, `test_sidecar_main.py`, `tests/storage/test_storage_catalog.py`, `test_storage_selection.py`, `test_storage_postgres_integration.py`, `tests/grocery/test_grocery_migrations.py` — merged registrations and pins.
- `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`, `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/renderer/app.test.tsx`, `tests/desktop/renderer/app.startup-busy.test.tsx`, `tests/desktop/renderer/probe/probeApiAdapter.test.ts` — merged method table, allowlist, root view, and bridge fake.
- `.dev/active/0070-probe-view-grocery-baseline/evidence/qa-gates/final-qc-python-static.2026-12-06T02-52.md`, `final-qc-typescript-static.2026-12-06T02-52.md`, `final-qc-pytest.2026-12-06T02-53.md`, `final-qc-jest.2026-12-06T02-53.md`, `coverage-comparison.2026-12-06T02-58.md`, `invariants-privacy.2026-12-06T02-58.md`, `ac-recheck.2026-12-06T02-58.md`, `local-final-qc.2026-12-06T02-59.md`, `self-review.2026-12-06T03-01.md`.

### Quality assessment prompts

- **Determinism:** unchanged; the App-level test controls answer delivery and the task end itself.
- **Isolation:** the reviewer's selection run left an empty scratch data directory empty.
- **Speed:** pytest 35 s for 4343 tests; Jest 5 s for 1265 tests.
- **Diagnostics:** the main-only allowlist test now also names the five expected methods.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | Reviewer privacy scan, range mode from `ed12221` to `HEAD`: PRV001 to PRV012 all 0 (generic rules; owner patterns apply in CI). |
| No unsafe subprocess or command construction | ✅ PASS | The merge added none to this branch's code. |
| Input validation at boundaries | ✅ PASS | Unchanged. |
| Renderer method allowlist | ✅ PASS | `orders.sync.submit` and `orders.sync.login_secret` stay main-only after the merge; `isAllowedMethod` rejects both, and the six methods of this branch are allowlisted. |
| Data boundary of the LLM request | ✅ PASS | Unchanged; `test_judge_payload_carries_only_description_and_merchant` passes. |
| Functional correctness of the composed feature | ✅ PASS | Both start-up tests pass with the merged `App`; the cross-feature task-slot interaction is recorded as a Medium epic hand-off. |
| Synthetic data only | ✅ PASS | The merge added no fixture value to this branch's side. |

---

## Research Log

No external research was required. Reviewer runs of this delta review (script under the session scratch directory, not committed; no file was created in the worktree apart from the review artifacts and the owner-directive decision file):

- `review4/d1.py`: the delta name-status list, the paths of `8adba9c..HEAD` outside the feature folder and the agent-memory folder (none), the commit messages of `334ac09..HEAD`, the acceptance-criteria check marks, and the evidence-location scan.
- Privacy scanner, range mode, over `f634de2..HEAD` and over `ed12221..HEAD`: exit 0, all rules 0.

Runs of the review at `f634de2`, carried and not repeated:

- `review3/m1.py`: commit messages of `334ac09..HEAD`, the files that differ from both merge parents, the removed lines against each parent, logical line counts, and the evidence-location scan.
- `review3/m2.py`: derived counts, the handshake example, both coverage reports, modification times, and the acceptance-criteria check marks.
- Launcher selections: 1003 pytest tests and 154 Jest tests, without coverage flags.

---

## Verdict

The delta `f634de2..7e660aa` is Markdown only, holds no personal or financial data and no session line, and changes no conclusion of the review at `f634de2`. The cycle 3 merge kept both sides in every union file, the pins equal the values derived from the merged tree, and merged code of other features changed only by this branch's registrations. Toolchain, coverage, file-size, and privacy checks pass on the merged code tree, and the local final-QC artifact is bound to the merged code head `8adba9c`. The change is ready for the child's DONE; `Privacy scan` with owner patterns (S-25), `Desktop packaging smoke`, and `Postgres integration (Linux)` are confirmed on the integration pull request, and the start-up task-slot interaction is handed to the epic.
