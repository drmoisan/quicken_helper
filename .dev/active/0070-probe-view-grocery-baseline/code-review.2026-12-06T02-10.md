# Code Review: Probe View and Grocery Baseline (#70)

---

**Review Date:** 2026-12-06
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0070-probe-view-grocery-baseline`
**Base Branch:** `origin/epic/all-in-one-helper-integration` (merge base `337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c`)
**Head Branch:** `feature/probe-view-grocery-baseline-70-exec-r1` at `2b84df60261e057cc1908cc1b19626918dc9cf02` (code tree of `cfa66ea5143a2ffc487374c0f0ec989364c89d37`; the two later commits add feature-folder evidence only)
**Review Type:** Re-audit (R4) after remediation cycles 1 and 2

---

## Executive Summary

The branch adds epic #62 child 8: the `probe.run` sidecar method with the QDX Probe view, the `quicken_helper/grocery/` package, five `grocery.*` sidecar methods with schemas and examples, five further `grocery` settings, and the Grocery Report view. The diff from the merge base is 265 files (28998 insertions, 161 deletions); 30 Python and 17 TypeScript files are production code. Since the first review (`code-review.2026-12-06T00-08.md`) the branch gained the cycle 1 fixes (commits `a526908` and `11b877c`) and the merge of the integration tip with children #65 and #68 (merge `21a21b6`, pin fix `cfa66ea`).

Evidence reviewed: the final-QC artifacts at 2026-12-06T01-52, the coverage comparison, the invariants and privacy artifact, the acceptance-criteria re-check, the self-review, both remediation plans, the PR context summary (generated 2026-12-06 02:02:49 UTC for head `2b84df6`, current), and direct inspection of the changed modules. The reviewer re-ran the first-review reproductions, ran the Python and Jest selections of the fixes and of the merged registrations through the launcher, compared every conflicted file with both merge parents, and ran the privacy scanner in range and tree mode.

The four blocking findings of the first review are closed. The merge resolution kept every registration and test of both sides. The upstream addition `eligible_from_stored_result` changes no existing behavior. No blocking finding remains.

**What changed since the first review:**
`quicken_helper/grocery/bls.py` (checked-month marker), `ports.py` and `repository.py` (replace semantics of `store_transaction`, new `delete_transactions`), `analysis.py` (reconciliation of stored state, refusal of a correction over an invalid list file), `line_analysis.py` (reuse rule), `item_source.py` (handle from the stored categorizer result), `lists_store.py` (backup file of the last valid lists), `quicken_helper/categorization/exclusion.py` (one added public function, DM-1), `desktop/renderer/grocery/groceryState.ts` and `GroceryReportView.tsx` (phases `opening` and `waiting`), their tests, and the merged registrations in `context.py`, `dispatcher.py`, `catalog.py`, `v1-methods.ts`, `app.tsx`, `jest.config.cjs`, and the handshake example.

**Top 3 risks:**
1. `desktop/shared/protocol/v1-methods.ts` has 795 logical lines; the next change that adds a method to it passes the 800-line hard limit unless the file is split first (Warning).
2. Three checks have no local equivalent and first run on the integration pull request: `Privacy scan` with owner patterns, `Desktop packaging smoke` with the grocery data file, and `Postgres integration (Linux)` with the grocery migrations and the new delete statements.
3. The start-up order fix relies on each view sending its first read in the commit of the ready status; a later view that chains start-up reads can still meet the analysis task (recorded residual risk; the Orders view has no retry).

**PR readiness recommendation:** **Ready** — no blocking finding; non-blocking notes and pending integration CI only.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `quicken_helper/grocery/analysis.py` | `GroceryAnalysisService.run` (the analysis loop before the store loop) | Carried from the first review, non-blocking. Cancellation is checked before each store call and once before the delete, after every judgment request and price lookup of the run has completed. A cancel sent during the slow part takes effect only when storing begins. | Call `check_cancelled` per order in the analysis loop and report progress there. | The task blocks every other sidecar method while it runs; a BLS timeout is 10 seconds per request, and the run can now send judgment requests at application start. | Inspection of `run` |
| Minor | `quicken_helper/categorization/exclusion.py` | comment above `_CONSTRUCTION_TOKEN` (line 46); `EligibleItem.__post_init__` (lines 126-132) | Non-blocking. The comment states that only `classify_item` passes the token, and the `TypeError` text reads "EligibleItem is constructed only by classify_item". The module and class docstrings were updated for the second constructor; these two texts were not. | Name both constructors in the comment and in the docstring of `__post_init__` in a later change; changing the error text needs a check of `test_direct_eligible_item_construction_raises`. | Comments should match the behavior after DM-1. | Inspection |
| Minor | `quicken_helper/grocery/analysis.py`, `quicken_helper/grocery/repository.py` | `_transactions_to_store`; `SqlGroceryRepository.store_transaction` | Non-blocking, by inspection only. `store_transaction` now removes the stored rows of its transaction key that are absent from the new line set, and a bounded run builds the line set from in-range items. If one transaction key holds items of two orders with order dates on both sides of a bound, a bounded run removes the out-of-range rows until the next unbounded run stores them again. The plan records the bounded-run limitation; before cycle 1 the rows stayed. Whether two orders can share a transaction key was not verified. | State the case in the `run` docstring, or compare stored and current row keys only for in-range orders. | The view sends only unbounded runs, so the delivered application does not reach the case; the `grocery.analysis.run` method accepts a range. | Inspection; `test_bounded_run_keeps_stored_transactions_outside_the_range` covers summaries outside the range, not a transaction that spans a bound |
| Minor | `quicken_helper/sidecar/payloads_grocery.py`, `desktop/renderer/grocery/GroceryTransactionRows.tsx` | report item serializer; `ItemRow` | Carried from the first review, non-blocking. The stored BLS period of a line is not part of the report item, so the view shows the baseline source without its period. | Add the period to the report item in a later change if the owner wants it shown. | The FR-27 result table lists no period, so the contract as delivered matches FR-27. | Inspection |
| Info | `quicken_helper/grocery/line_analysis.py`, `quicken_helper/grocery/judge.py` | `_reusable_lines`; `ClaudeGroceryJudge.judge` | A `Judgment` line with the low-confidence flag is judged again by every run, which is the intended fix of finding 1. When the model itself answers with low confidence, the item causes one request at each application start until the user corrects it. Requests are one per item, not grouped. | None for this child. Consider a retry limit or grouping if the cost summary shows repeated requests. | Cost and start-up duration grow with the number of unsure items; the plan records the behavior under Open Questions. | Inspection; `test_fallback_line_is_judged_again_by_a_later_run` |
| Info | `quicken_helper/categorization/exclusion.py`, `quicken_helper/grocery/item_source.py` | `eligible_from_stored_result`; `_eligibility` | Without a loaded QIF the handle rests on the stored categorizer result. If the matched transaction changed after the categorization run (for example it became a transfer), the stored result still stands in until the next categorization run. With a loaded transaction the live `classify_item` decision governs. | None. The premise is stated in the function docstring. | The item was already eligible when upstream stored the row; the request carries only description and merchant. | Inspection of `pipeline.resolve_items` (lines 388-398): a row is produced only after `classify_item`, and an exclusion is recorded in `excluded_reason` |
| Info | `CLAUDE.md` | `## Architecture` | Carried. The architecture list does not name the `grocery` package. | Add the package line on the integration branch. | Standing instructions should list every application package. | Inspection |
| Info | `desktop/renderer/grocery/groceryState.ts` | `correction_done` | Carried. After a correction the view neither refreshes the report nor starts an analysis; the next analysis is at the next application start. | None required by FR-33. | The user sees the old classification until the application restarts. | Inspection |
| Info | `contracts/sidecar-protocol/v1/examples/system.handshake.response.json` | `methods` | The example lists the six methods of this branch and `orders.amazon.import`, and no `review.*`, `categories.*`, `orders.list`, or `settings.*` method. The same holds on the integration tip, so the merge dropped nothing; the example is not an exhaustive list. | None for this child. | Observation for the epic; the handshake result itself is tested against the registered methods. | `git diff` of the file against both merge parents: 6 and 1 added lines, 0 removed |
| Warning | `desktop/shared/protocol/v1-methods.ts` | whole file | 795 logical lines, at or above the 700-line advisory tier and below the 800-line hard limit (784 at the first review). | Move further type groups to sibling type-only modules, as `v1-grocery.ts` and `v1-review.ts` do, before the next change that adds a method. | `## File Size Limit` of `.claude/rules/general-code-change.md`: advisory tier, no gate fails. | Reviewer logical line count |

No Blocker and no blocking Major finding. Four Minor findings, five Info notes, and one file-size Warning, all non-blocking.

---

## Closure of the First-Review Findings

| First-review finding | Status | Fix | Tests that fail if the fix regresses | Reviewer check on the reviewed head |
|---|---|---|---|---|
| 1 `grocery-judgment-unreachable-in-app` | Closed | (a) `OrderAnalyzer._reusable_lines` does not reuse a `Judgment` line with the low-confidence flag, and recomputes stored deposit lines of an order when one of its purchase items is analyzed again. (b) `item_source._eligibility` builds the handle from the stored categorizer result through `eligible_from_stored_result` when no transaction is loaded; a loaded transaction still uses `classify_item`. The spec is unchanged (PD-OD-14 and FR-33 as written). | `test_fallback_line_is_judged_again_by_a_later_run`, `test_confident_judgment_line_is_reused`, `test_deposit_after_a_rejudged_item_inherits_the_new_class`; `test_eligibility_is_built_from_the_stored_result_without_a_loaded_transaction`, `test_eligibility_is_none_for_a_stored_exclusion`; in the delivered wiring over in-memory SQLite, `test_run_without_loaded_qif_sends_one_judgment_request` (asserts exactly one model request with the description and merchant, with the default empty transactions mapping) and `test_fallback_line_is_judged_after_a_key_is_stored` | `probe1.py`: run 1 stores `NECESSARY`, `Judgment`, flags `review, low_confidence` with 1 judge call; run 2 with a handle stores `DISCRETIONARY` without the flag, 2 judge calls (first review: 0 further calls) |
| 2 `bls-cache-returns-earlier-month` | Closed | `BlsPriceSource.lookup` answers from the cache only when the cached period is the purchase month, or when a checked-month marker (`bls_checked`, a price-cache row) of the purchase month is younger than the refresh age; a failed request writes no marker and falls back to the cache. | `test_cached_earlier_month_does_not_answer_a_later_published_month`, `test_unpublished_purchase_month_requests_once_inside_refresh_age`, `test_fresh_earlier_month_without_marker_is_requested`, `test_marker_without_cached_month_is_requested`, `test_failed_request_writes_no_marker` | `probe1.py`: January lookup returns `2026-01` and 3.00, March lookup returns `2026-03` and 4.00, 2 requests (first review: `2026-01` both times, 1 request) |
| 3 `stale-grocery-rows-in-report` | Closed | `store_transaction` replaces the item rows of its transaction key inside one database transaction; the port gained `delete_transactions`; `run` stores a transaction again when its stored row keys differ from its current lines or its summary is missing, does not reuse a line of another transaction key, and deletes in-range summaries that no current item supports. | `test_item_leaving_the_set_removes_its_row_and_keeps_status_ok` (both `reanalyze` values), `test_repaired_order_moves_rows_and_removes_the_old_summary`, `test_unpaired_order_removes_rows_and_summary`, `test_unchanged_item_set_stores_and_deletes_nothing`; repository tests `test_store_transaction_removes_rows_absent_from_the_new_line_set`, `test_failed_store_keeps_the_previous_rows`, `test_delete_transactions_removes_summaries_and_rows` | `probe3.py`: case A totals 3.00, status `ok`, 1 row (first review: `mismatch`, 2 rows); case B one transaction `txn-0002`, totals 3.00 (first review: 6.00); case C totals 0 and no transaction (first review: 6.00) |
| 4 `startup-analysis-busies-sidecar` | Closed | The reducer opens with the two start-up reads (phase `opening`) and requests the analysis only after both were answered once; a -32007 answer to the analysis start moves to `waiting` without an error text, and the start is sent again when a task ends. `OrdersView.tsx` is not in the branch diff. | `tests/desktop/renderer/app.startup-busy.test.tsx`: `no view shows a busy error after start-up` (asserts `orders.match.list` precedes `grocery.analysis.run`, no request received -32007, and no busy sentence in `main`) and `the analysis start waits when another task is running`; reducer and view tests of the two phases. The task check of P2-T2 records that both App tests fail with the reducer of `a526908`. | Reviewer launcher run on the reviewed head: both tests pass with the merged `App`, which also mounts `ReviewView`. `ReviewView` sends one start-up read (`review.rows.list`) and no chained read (inspection). |

The non-blocking Major finding of the first review (invalid working list file, FR-17) is also closed: `FileGroceryListStore` keeps the last valid text in a sibling backup file through the injected seams, and `GroceryAnalysisService.correct` raises `CorrectionError` before any write while the working file is invalid (`test_invalid_file_uses_the_backup_across_store_instances`, `test_correct_is_refused_while_the_list_file_is_invalid`). The Minor finding on the -32007 answer to the analysis start is closed by the `waiting` phase. The Minor finding on the `float` count is closed by `invariants-privacy.2026-12-06T01-57.md`.

---

## Merge Resolution Audit (cycle 2)

Each conflicted file was compared with the integration tip `337f4eb` and with the pre-merge branch head `cfd0462`. A dropped registration or test would appear as a removed line against one of the two parents.

| File | Lines added / removed against `337f4eb` | Lines added / removed against `cfd0462` | Removed lines |
|---|---|---|---|
| `quicken_helper/sidecar/context.py` | 14 / 0 | 94 / 0 | none |
| `quicken_helper/sidecar/dispatcher.py` | 10 / 4 | 9 / 5 | the module docstring sentence that lists the method families, rewritten to name both sides |
| `quicken_helper/storage/catalog.py` | 2 / 0 | 2 / 0 | none |
| `desktop/shared/protocol/v1-methods.ts` | 35 / 2 | 13 / 2 | two `grocery` settings type lines replaced by the `v1-grocery` types (this branch); `MethodMap` header and the `splits.mode` type replaced by the `v1-review` forms (#68) |
| `desktop/renderer/app.tsx` | 6 / 2 | 3 / 1 | the component comment, rewritten to list every view |
| `jest.config.cjs` | 26 / 0 | 13 / 0 | none |
| `system.handshake.response.json` | 6 / 0 | 1 / 0 | none |
| `tests/desktop/contracts/protocol-v1.contract.test.ts` | 40 / 1 | 6 / 0 | one settings fixture line, widened to the five grocery settings |
| `tests/desktop/shared/ipc/channels.test.ts` | 1 / 1 | 1 / 1 | the allowlist length pin |
| `tests/desktop/shared/protocol/v1-methods.test.ts` | 1 / 1 | 1 / 1 | the `expectedCount` pin |
| `tests/sidecar/test_sidecar_context.py` | 34 / 0 | 21 / 1 | one import line, widened |
| `tests/sidecar/test_sidecar_contract.py` | 93 / 1 | 34 / 1 | the schema-file count pin |
| `tests/storage/test_storage_catalog.py` | 4 / 1 | 4 / 1 | one test docstring, rewritten to name five providers |
| `tests/sidecar/test_sidecar_main.py` (not conflicted) | 1 / 1 | 1 / 1 | the sidecar module count pin |
| `tests/desktop/renderer/app.test.tsx` (not conflicted) | 32 / 7 | 23 / 0 | listener count pins and their comments |
| `tests/grocery/test_grocery_migrations.py` (pin fix `cfa66ea`) | 123 / 0 | 3 / 3 | the provider position pin and its comment |

Pins against the merged set:

| Pin | Integration tip | Pre-merge branch | Merged | Check |
|---|---|---|---|---|
| `METHOD_NAMES` count (`expectedCount`) | 45 | 43 | 51 | 45 + 6 methods of this branch; 43 + `orders.amazon.import` + 7 `review.*` |
| Renderer allowlist length (`channels.test.ts`) | 42 | 40 | 48 | 42 + 6; 40 + 8 |
| Schema-file count (`test_contract_completeness`) | 51 | 48 | 57 | 51 + 6 method schemas of this branch |
| Sidecar module count (`test_sidecar_main.py`) | 20 | 20 | 23 | 20 + `handlers_grocery`, `handlers_probe`, `payloads_grocery` |
| Status listener count (`app.test.tsx`) | 2 | 4 | 4 | status store plus the Convert, QDX Probe, and Grocery Report adapters; the Review view reads status through the Merge port |
| Grocery provider position (`MIGRATION_PROVIDERS`) | absent | index 3 | index 4 | the splits provider precedes the grocery provider |

The dispatcher registers `AMAZON_ORDER_HANDLERS`, `REVIEW_HANDLERS`, `PROBE_HANDLERS`, and `GROCERY_HANDLERS`; `App` mounts `ProbeViewHost`, `ReviewView`, and `GroceryReportHost`; `jest.config.cjs` keeps the per-file threshold lists of #68 and of this branch. The contract session drives `orders.amazon.import`, the review steps, `probe.run`, and the five grocery methods. The reviewer's launcher runs of these test files pass (669 pytest tests and 163 Jest tests in the selections), and no conflict marker remains (`invariants-privacy.2026-12-06T01-57.md` check 16).

---

## Upstream Function `eligible_from_stored_result` (DM-1)

- The diff of `quicken_helper/categorization/exclusion.py` against the merge base adds the function, its `__all__` entry, and docstring text; the four removed lines are docstring lines of the module and of `EligibleItem`. `classify_item`, the construction token, `EligibleItem.__post_init__`, and every other symbol are unchanged.
- `tests/categorization/test_exclusion.py` has 64 added lines and no removed line, so every existing test, including `test_direct_eligible_item_construction_raises`, runs unchanged and passes.
- The function returns an item only when the stored row belongs to the candidate, records no exclusion, and the candidate is not a refund. Its premise holds in the upstream code: `pipeline.resolve_items` calls `classify_item` on the real transaction for every item before a result exists, and records an exclusion in `excluded_reason`.
- No other file under `quicken_helper/categorization/`, `quicken_helper/orders/`, `quicken_helper/splits/`, `quicken_helper/categories/`, or `quicken_helper/credentials/` is in the branch diff. The only callers are `classify_item` paths that existed before and the new call in `quicken_helper/grocery/item_source.py`.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- The reuse decision is one function (`_reusable_lines`) with the three exclusions stated in one comment, and the deposit rule keeps inheritance consistent with the classes of the current run.
- The checked-month marker uses the existing price-cache operations under a separate source name, so `_best_cached` can never return a marker as a price and no migration was needed.
- `store_transaction` holds the deletes and both upserts in one `Database.transaction()` block; `test_failed_store_keeps_the_previous_rows` shows that a failed store removes nothing.
- The reconciliation is expressed as two pure helpers (`_transactions_to_store`, `_unsupported_transactions`) with the range rule stated, and a run over an unchanged item set makes no store call and no delete call.
- The upstream guard is kept: the grocery package obtains an `EligibleItem` only through the two upstream constructors.

#### Typing and API notes

- No `Any`, no `# type: ignore`, and no new suppression. The port change (`delete_transactions`, replace semantics of `store_transaction`) is implemented in the SQL adapter and the fake in the same commit. New public surface since the first review: `eligible_from_stored_result`, `CHECKED_SOURCE_NAME`, `BACKUP_SUFFIX`, and `GroceryRepository.delete_transactions`. No protocol schema changed in either cycle.

#### Error handling and logging

- `correct` fails fast with `CorrectionError` before any write when the working list file is invalid; the message holds no item text and no path. Log records of the new paths carry counts only.

### TypeScript implementation audit

#### What changed well

- The reducer records the first answer of each start-up read of any kind (result, error, or busy), so the analysis start cannot stall on a failed read, and it starts the analysis exactly once.
- The `waiting` phase reuses the buffered task-end handling of `starting`, so a task end that arrives before the busy answer is not lost (`replays a buffered task end into the waiting phase`).
- The App-level test models the busy rule at request arrival and delivers one answer per render step, which reproduces the request order of the running application.

#### Type safety and maintainability

- No `any`, `eslint-disable`, or `@ts-` directive in the added lines; dependency-cruiser reports no violation over 98 modules.

#### Error handling and logging

- A busy answer to the analysis start is no longer shown as an error; any other rejection keeps the `failed` phase with its text.

---

## Test Quality Audit

4041 pytest tests and 1039 Jest tests pass in the final full runs on the merged code tree, and every changed production file is at 100% line and branch coverage. Each first-review finding has a test of the composed behavior, and the fail-before condition is recorded for the App-level test by a run against the earlier reducer. For the Python fixes the fail-before condition follows from the reviewer's first-review reproductions, which showed the defect on the earlier head and show the corrected behavior now.

### Reviewed test and QA artifacts

- `tests/grocery/test_grocery_analysis_rejudge.py`, `test_grocery_analysis_reconcile.py`, `test_grocery_wiring_judgment.py`, `test_grocery_bls.py`, `test_grocery_repository.py`, `test_grocery_item_source.py`, `test_grocery_lists_store.py` — the cycle 1 behavior tests.
- `tests/categorization/test_exclusion.py` — four added tests of the stored-result constructor.
- `tests/desktop/renderer/app.startup-busy.test.tsx`, `tests/desktop/renderer/grocery/groceryState.test.ts`, `GroceryReportView.test.tsx`, `tests/desktop/renderer/app.test.tsx` — start-up order, reducer phases, and the merged root.
- `tests/sidecar/test_sidecar_contract.py`, `test_sidecar_context.py`, `test_sidecar_main.py`, `tests/storage/test_storage_catalog.py`, `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`, `tests/desktop/contracts/protocol-v1.contract.test.ts` — merged registrations and pins.
- `.dev/active/0070-probe-view-grocery-baseline/evidence/qa-gates/final-qc-pytest.2026-12-06T01-52.md`, `final-qc-jest.2026-12-06T01-52.md`, `final-qc-python-static.2026-12-06T01-52.md`, `final-qc-typescript-static.2026-12-06T01-52.md`, `coverage-comparison.2026-12-06T01-52.md`, `invariants-privacy.2026-12-06T01-57.md`, `ac-recheck.2026-12-06T01-57.md`, `self-review.2026-12-06T01-59.md`.

### Quality assessment prompts

- **Determinism:** injected clocks; the App-level test controls answer delivery and the task end itself; no timer.
- **Isolation:** fakes at the port boundary, in-memory SQLite, injected file seams; the reviewer's selection run left an empty scratch data directory empty.
- **Speed:** pytest 35 s for 4041 tests; Jest 5 s for 1039 tests.
- **Diagnostics:** assertions compare request lists, exact decimal strings, stored key sets, and error codes.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | Reviewer privacy scan, range mode from the merge base to `HEAD` and tree mode: PRV001 to PRV012 all 0 (generic rules; owner patterns apply in CI). |
| No unsafe subprocess or command construction | ✅ PASS | No `subprocess`, `eval`, or `exec` in the added production code. |
| Input validation at boundaries | ✅ PASS | Closed param readers; list and override files validated on load; BLS values matched against a decimal pattern. |
| Error handling remains explicit | ✅ PASS | Specific exception types; a failed BLS request falls back to the cache and writes no marker. |
| Configuration / path handling is safe | ✅ PASS | The backup file is a sibling of the working list file under the user data directory; a correction over an invalid file is refused. No backup or working list file is tracked. |
| Data boundary of the LLM request | ✅ PASS | The handle comes only from the two upstream constructors; a stored exclusion or a refund gives no handle; `test_run_without_loaded_qif_sends_one_judgment_request` and `test_judge_payload_carries_only_description_and_merchant`. |
| Functional correctness of the composed feature | ✅ PASS | The four first-review reproductions show the corrected behavior; see the closure table. |
| Synthetic data only | ✅ PASS | Default list, examples, and fixtures use invented names and amounts. |

---

## Research Log

No external research was required. Reviewer runs (scripts under the session scratch directory, not committed; no file was created in the worktree apart from the review artifacts and the owner-directive decision file):

- `probe1.py` and `probe3.py` of the first review, re-run unchanged against the reviewed head.
- `review-r4/cov.py`: per-file coverage of every production file of the branch diff, new-file totals, and logical line counts of the 117 covered files.
- Launcher selections: 669 pytest tests and 163 Jest tests, without coverage flags.

---

## Verdict

The remediation closed the four blocking findings with fixes that are local, keep the spec and the upstream guard unchanged, and are covered by tests of the composed behavior. The merge of the integration tip kept every registration and test of both sides, and the pins match the merged set. Toolchain, coverage, file-size, and privacy checks pass on the merged code tree. The change is ready for the child's DONE; `Privacy scan` with owner patterns (S-25), `Desktop packaging smoke`, and `Postgres integration (Linux)` are confirmed on the integration pull request.
