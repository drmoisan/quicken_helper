# Code Review: Probe View and Grocery Baseline (#70)

---

**Review Date:** 2026-12-06
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0070-probe-view-grocery-baseline`
**Base Branch:** `origin/epic/all-in-one-helper-integration` (merge base `31e0ea028d6401993e8132d82cf971756691e0bc`)
**Head Branch:** `feature/probe-view-grocery-baseline-70-exec-r1` at `6cb664db43bae4c7db3b4328f7820f8a1377f6dc` (code head `87c168720380a163435b4ec2fc5fa786798802ff`; the last commit adds feature-folder evidence only)
**Review Type:** Initial review

---

## Executive Summary

The branch adds epic #62 child 8: the long-running `probe.run` sidecar method with the QDX Probe view, the `quicken_helper/grocery/` package (pure core, list and override files, BLS price source, storage through catalog migrations, item source and judge adapters, wiring), five `grocery.*` sidecar methods with schemas and examples, five further `grocery` settings, and the Grocery Report view. The diff is 193 files (24129 insertions, 155 deletions); 29 Python and 17 TypeScript files are production code. Evidence reviewed: the final-QC artifacts at 2026-12-05T23-52, the coverage comparison, the invariants and privacy artifact, the self-review, the Phase 0 decision record, the PR context summary (head `6cb664d`, current), and direct inspection of the grocery, sidecar, settings, and renderer modules. The reviewer ran four reproductions (three Python scripts against the committed fakes and the default wiring over a scratch data directory, and one Jest reproduction that rendered `App` with the committed fake bridge) and the privacy scanner in range and tree mode.

The pure core is small, exact in `Decimal`, and well separated from I/O; the toolchain is clean and every changed production file measures 100% line and branch coverage. The unit tests verify each module against its port. Four defects were found in the behavior of the composed feature, which no test exercises: the judgment path cannot run in the desktop application, the BLS cache returns an earlier month for a later purchase month, stored rows are never removed so the report can double count or show a false mismatch, and the analysis that starts when the application starts makes the sidecar busy while the Orders view is still loading.

**What changed:**
`quicken_helper/grocery/` (21 modules and the default list resource), `quicken_helper/sidecar/handlers_probe.py`, `handlers_grocery.py`, `payloads_grocery.py`, `context.py` (two defaulted service fields), `dispatcher.py` (two handler tables), `quicken_helper/settings/model.py` and `validation.py` (five settings), `quicken_helper/storage/catalog.py` (one migration provider), 20 added and 4 modified contract files, `desktop/renderer/probe/` and `desktop/renderer/grocery/`, `desktop/shared/protocol/v1-grocery.ts`, `v1-methods.ts`, `app.tsx`, `jest.config.cjs` per-file thresholds, and the `package:sidecar` script.

**Top 3 risks:**
1. No unlisted item is ever judged by the model in the desktop application; every such item is stored as necessary with the review flag (finding 1).
2. Report totals can include rows of items that are no longer grocery items or whose order was paired again, and a recomputed transaction can be shown as a mismatch (finding 3).
3. The analysis task that starts with the application answers -32007 to requests of other views during start-up (finding 4).

**PR readiness recommendation:** **Needs Revision** — four blocking findings, all remediable on the branch without an external dependency.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Blocker | `quicken_helper/grocery/analysis.py`, `quicken_helper/grocery/item_source.py`, `quicken_helper/sidecar/handlers_grocery.py`, `desktop/renderer/grocery/groceryState.ts` | `GroceryAnalysisService.run` (lines 225-230), `_eligibility` (lines 85-108), `loaded_transactions` (lines 79-100), `applyStatus` (lines 194-219) | `grocery-judgment-unreachable-in-app`: the Grocery Report view is always mounted by `App` and starts `grocery.analysis.run` exactly once, when the sidecar first reports ready. At that time the sidecar has no loaded QIF (`state.data.qif_path` is set only by `session.load_qif`), so `loaded_transactions` is empty, every item gets no eligibility handle, and `ClaudeGroceryJudge.judge` returns the fallback (necessary, low confidence) without a request. The run stores that line for the current list version, and a later run reuses every stored line of that version, so the item is not judged again even when a handle and an API key exist. The view sends no `reanalyze` and has no second start. The same reuse makes a fallback caused by a missing API key or an `LlmFailure` permanent until the list version changes, which contradicts the comment in `line_analysis.py` line 219 ("a later run asks again"). | Decide the binding in a remediation plan. Two parts are needed: (a) do not reuse a stored line that carries the fallback (for example a line with `low_confidence` that came from no request), so a later run retries; (b) make a run with a usable handle reachable from the application, either by building the eligibility handle without a loaded QIF from the stored categorizer result (the reconciliation record names a sanctioned upstream constructor as the alternative) or by starting a further run after a QIF load. Option (b2) changes PD-OD-14 and the "once on open" rule of FR-33 and would need a recorded decision. Add a test at service level (fallback line, then a run with a handle calls the judge) and one at application level. | Issue #70, FR-13(c), FR-14, and the user story state that unlisted items are judged through the LLM client wrapper; in the delivered application that never happens and discretionary spend of unlisted items is reported as necessary. | Reviewer script `probe1.py`: run 1 with no handle stores `NECESSARY`, `Judgment`, flags `review, low_confidence`; run 2 with a handle analyzes 0 items and makes 0 further judge calls; only `reanalyze=True` calls the judge. Grep: `runAnalysis` is called once with `{}` (`GroceryReportView.tsx` line 40); `qif_path` is assigned only in `data_session.py` line 115 and `handlers_session.py` line 92 |
| Major | `quicken_helper/grocery/bls.py` | `BlsPriceSource.lookup` and `_best_cached` (lines 189-254) | `bls-cache-returns-earlier-month`: `_best_cached` returns the latest cached month at or before the purchase month, and `lookup` returns it without a request when it is younger than the refresh age. A cached earlier month therefore answers a later purchase month whose value is published. Within one run, the first item of a series fixes the month for every later item of that series with a later purchase date, and the lines are stored with that price. | Use the cache without a request only when the cached period is the purchase month (or when a previous request within the refresh age already established that no later month at or before the purchase month is published); otherwise request the series. Add a test with two purchase months and one series. | FR-18 and the acceptance criterion require the BLS value for the purchase month, else the latest earlier published month. FR-20 limits re-requests of a cached period; it does not allow another period to stand in for one that was never requested. | Reviewer script `probe1.py`: canned reply with 2026-M01 = 3.00 and 2026-M03 = 4.00; lookup for a January purchase, then for a March purchase, returns `2026-01` and `3.00` both times with 1 request |
| Major | `quicken_helper/grocery/analysis.py`, `quicken_helper/grocery/repository.py`, `quicken_helper/grocery/ports.py`, `quicken_helper/grocery/report.py` | `GroceryAnalysisService.run` (lines 243-272), `SqlGroceryRepository.store_transaction` (upsert only), `_status` (lines 125-144) | `stale-grocery-rows-in-report`: the repository only upserts; no code removes an item row or a summary row. (a) When an item leaves the grocery set (its category is corrected, or it is returned) and its transaction is stored again, the summary is recomputed without it but its row stays, so `report._status` recomputes a different sum and reports `mismatch` for a transaction whose arithmetic is correct. (b) When an order is paired with another transaction, the item rows move to the new key and the old summary stays without rows; the report lists both and the totals count the purchase twice. (c) When an order is unpaired, its rows and summary stay in the report. `reanalyze` does not correct any of the three. | Make the stored state follow the item set of the analyzed range: when a transaction is stored, remove item rows of that transaction key (and of the same order keys) that are not in the new line set, and remove summaries and rows of the range that no current item supports. This needs a delete operation on the `GroceryRepository` port. Add service tests for the three cases and a repository test. | The acceptance criterion defines the report totals against the grocery pre-tax subtotal, the sum of the grocery item line totals (PD-OD-12); with stale rows the totals are not that sum, and FR-24 reserves `mismatch` for a failed partition. | Reviewer script `probe3.py` against the committed fakes (same keys as the SQL repository): case A after `reanalyze` reports subtotal 3.00 with status `mismatch` and 2 item rows; case B reports two transactions and totals 6.00 for one 3.00 purchase; case C keeps 6.00 after the item set is empty |
| Major | `desktop/renderer/grocery/groceryState.ts`, `desktop/renderer/grocery/GroceryReportView.tsx`, `desktop/renderer/app.tsx`, `desktop/renderer/orders/OrdersView.tsx` | `applyStatus` (lines 198-207), `useGroceryRequests` (lines 114-139), `refreshLists` in `OrdersView.tsx` (lines 167-181) | `startup-analysis-busies-sidecar`: on the first ready status the Grocery Report view sends `grocery.report.get`, `grocery.overrides.status`, and `grocery.analysis.run` in the same commit in which the Orders view sends `orders.list`. The Orders view sends `orders.match.list` only after `orders.list` is answered, which is after the analysis task was requested. While a task is registered the dispatcher answers -32007 to every non-control method, and the Orders view shows "Another operation is running." and does not retry. The request order is deterministic; whether the second Orders request meets a running task depends on the task duration. | Do not let the automatic analysis collide with the start-up requests of other views: for example start the analysis only after the other start-up reads have been answered, or make the Orders start-up load retry after -32007 as the grocery view does, or make the automatic start conditional on the view being opened by the user. Add an `App`-level test with a bridge that answers -32007 while the analysis task is open. | The change makes an existing view (issue #64) fail its initial load on a cold start, with no user action involved; FR-11 states that the analysis adds no prompt or manual work. | Reviewer Jest reproduction (rendered `App` with `FakeQuickenHelperApi`, status ready after mount, bridge answering -32007 after `grocery.analysis.run` until the task ends): request order `orders.list`, `grocery.report.get`, `grocery.overrides.status`, `grocery.analysis.run`, `orders.match.list -> -32007`; Orders region shows the busy warning. Reviewer timing (`probe2.py`, default wiring, empty scratch data directory): one analysis run takes 13 ms to 85 ms with no stored order. The collision was not observed in a running Electron application; it is likely, not confirmed |
| Major | `quicken_helper/grocery/lists_store.py`, `quicken_helper/grocery/wiring.py`, `quicken_helper/grocery/analysis.py` | `FileGroceryListStore._previous_valid` (lines 115-124), `default_grocery_service`, `GroceryAnalysisService.correct` (line 346) | Non-blocking. The "previous valid copy" is held in the store instance, and the handlers build a new service and store per request, so for an invalid working file the active copy is always the shipped default, not the last valid user copy. `correct` then loads the default lists, applies the correction, and saves, which overwrites the user's edited file and discards its other entries. | Keep the last valid lists outside the per-request store (for example a sibling backup file written on each valid load or save, or a process-level holder), and refuse a correction while the working file is invalid. | FR-17 states that an invalid edit is rejected with the previous valid copy kept active. No acceptance criterion covers the case, so it is not counted as blocking. | Inspection: `handlers_grocery.py` calls `context.services.grocery_service()` in every handler; `compose_grocery_ports` constructs `FileGroceryListStore` on each call |
| Minor | `quicken_helper/grocery/analysis.py` | `run` (lines 237-251) | Cancellation is checked only in the storing loop, after every judgment request and price lookup of the run has completed; progress starts at the same point. A cancel sent during the slow part takes effect only when storing begins. | Call `check_cancelled` per order in the analysis loop and report progress there. | The task blocks every other sidecar method while it runs; a BLS timeout is 10 seconds per request. | Inspection |
| Minor | `desktop/renderer/grocery/groceryState.ts` | `groceryReducer`, case `analysis_rejected` (lines 239-245) | An `grocery.analysis.run` answered -32007 on open ends in phase `failed` with the busy text and is not sent again, while the report and override requests wait and retry. | Treat -32007 for the analysis start as waiting, and start it when the running task ends. | FR-33 states that the view tolerates -32007 by retrying after the running task finishes. | Inspection |
| Minor | `.dev/active/0070-probe-view-grocery-baseline/evidence/qa-gates/invariants-privacy.2026-12-05T23-52.md` | Check 4 | The artifact reports 0 case-insensitive matches of `float` in `quicken_helper/grocery/`. The reviewer count is 6 matches in 4 files (`bls.py` 3: the `timeout` parameter type twice and `timeout_seconds`; `model.py`, `overrides.py`, `units.py` 1 each in docstrings or comments). None is a money or price path, so the acceptance criterion holds; the recorded count is inaccurate. | Correct the count in the next evidence artifact and state the non-money matches. | Evidence should match what a re-run shows. | `grep -rnic float quicken_helper/grocery/*.py` |
| Minor | `quicken_helper/sidecar/payloads_grocery.py`, `desktop/renderer/grocery/GroceryTransactionRows.tsx` | report item serializer; `ItemRow` | The stored BLS period of a line is not part of the report item, so the view shows the baseline source without its period. | Add the period to the report item in a later change if the owner wants it shown. | The spec risk section says the report labels each baseline with its source and period; the FR-27 result table does not list a period, so the contract as delivered matches FR-27. | Inspection |
| Info | `CLAUDE.md` | `## Architecture` | The architecture list does not name the `grocery` package (the same gap exists for `categorization` and `categories` from issue #66). | Add the package lines on the integration branch. | Standing instructions should list every application package. | Inspection; self-review row A2-23 |
| Info | `quicken_helper/grocery/judge.py` | `ClaudeGroceryJudge.judge` | One model request and one run record per unlisted item; requests are not grouped per merchant. | None for this child; consider grouping when the judgment path is made reachable. | Cost and duration grow linearly with the number of unlisted items, and the task blocks other methods. | Inspection |
| Info | `desktop/renderer/grocery/groceryState.ts` | `correction_done` | After a correction the view neither refreshes the report nor starts an analysis; the notice says the next analysis uses the corrected list, and the next analysis is at the next application start. | None required by FR-33; state it in the user documentation or revisit with finding 1. | The user sees the old classification until the application restarts. | Inspection |
| Warning | `desktop/shared/protocol/v1-methods.ts` | whole file | 784 logical lines, at or above the 700-line advisory tier and below the 800-line hard limit (750 at the merge base). | Move further type groups to sibling type-only modules, as `v1-grocery.ts` does, before the next child adds methods. | `## File Size Limit` of `.claude/rules/general-code-change.md`: advisory tier, no gate fails. | Reviewer logical line count |

One Blocker and three blocking Major findings. One non-blocking Major finding, three Minor findings, three Info notes, and one file-size Warning.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- `buckets.py`, `units.py`, `normalize.py`, `lists.py`, and `baseline.py` are pure and use one `decimal.Context`; `baseline_line` is the only rounding step, and `check_transaction` sums the four columns independently.
- `OrderAnalyzer` applies the FR-13 precedence in one place (deposit pattern, list, judgment) and feeds stored classes into deposit inheritance, so an incremental run gives a new deposit the same class as a full run.
- `wiring.py` composes every adapter over lazy accessors; constructing `SidecarServices` or a service touches no file, database, or network, and storage outages surface as -32002 from the operation.
- `judge.py` sends nothing without an eligibility handle that matches the request and a stored key, records each request as one finished run with usage and cost, and has its own reply parser that maps a malformed reply to a flagged result.
- `handlers_probe.py` checks the QDX path before a task starts and derives the report locations by the CLI rule; `quicken_helper/legacy/qdx_probe.py` is unchanged.

#### Typing and API notes

- Frozen `kw_only` dataclasses and `Protocol` ports; no `Any` in production code; `cast` is used only after `isinstance` narrowing of decoded JSON. The opaque eligibility handle is typed `object` in the core and narrowed in `judge.py`.
- New public surface: the `grocery` package, `SidecarServices.run_probe` and `grocery_service` (both defaulted), six protocol methods, and five optional settings keys. No existing method schema changed; `common.schema.json` differs by two additive hunks inside the `grocery` settings objects.

#### Error handling and logging

- Every `except` clause names specific types. `_mapped_errors` maps storage outages to -32002 and file errors to -32003 without the exception message, which can hold a host path.
- Log records carry counts, statuses, and exception type names only. The two `# noqa: S310` comments in `bls.py` use the pre-authorized format; the URL is one of two HTTPS constants and a timeout is set.

### TypeScript implementation audit

#### What changed well

- Each view follows the Convert structure: host, type-only port, adapter, reducer, view. The adapters are the only modules that know the bridge, and they validate every result with guards in `groceryResults.ts` and `probeParams.ts`.
- `groceryState.ts` buffers task ends that arrive before the start response and retries the report and override requests after -32007.
- Decimals stay strings from the protocol types to the rendered text.

#### Type safety and maintainability

- No `any`, type assertion on untrusted data, `eslint-disable`, or `@ts-` directive in the added production files; dependency-cruiser reports no violation; the preload bridge, the main process, and `desktop/shared/ipc` are unchanged.

#### Error handling and logging

- Probe errors -32003 `not_found` and -32007 have inline texts; a rejected bridge call becomes a -32603 outcome in the adapter, so the views do not catch. The gaps are the missing retry of the analysis start (Minor) and the collision with other views at start-up (finding 4).

---

## Test Quality Audit

3538 pytest tests and 930 Jest tests pass, the bucket invariants have derandomized Hypothesis properties, and every changed production file is at 100% line and branch coverage. The gaps are behavioral: no test runs the service twice with a fallback judgment in between, no test asks the BLS source for two purchase months of one series, no test changes the item set between runs, and no `App`-level test models a sidecar that is busy during the automatic analysis.

### Reviewed test and QA artifacts

- `tests/grocery/test_grocery_analysis.py`, `test_grocery_analysis_classification.py`, `test_grocery_analysis_operations.py`, `test_buckets_properties.py` — classification, incremental and `reanalyze` runs, mismatch, properties.
- `tests/grocery/test_grocery_bls.py`, `test_grocery_judge.py`, `test_grocery_item_source.py`, `test_grocery_wiring.py` — adapters over canned payloads and in-memory storage.
- `tests/sidecar/test_sidecar_handlers_grocery.py`, `test_sidecar_handlers_probe.py`, `test_sidecar_probe_parity.py`, `test_sidecar_contract.py` — protocol behavior, parity with `run_probe`, contract completeness.
- `tests/desktop/renderer/grocery/*.test.ts(x)`, `tests/desktop/renderer/probe/*.test.ts(x)`, `tests/desktop/renderer/app.test.tsx` — reducers, adapters, views, and the root.
- `.dev/active/0070-probe-view-grocery-baseline/evidence/qa-gates/final-qc-pytest.2026-12-05T23-52.md`, `final-qc-jest.2026-12-05T23-52.md`, `coverage-comparison.2026-12-05T23-52.md`, `invariants-privacy.2026-12-05T23-52.md`, `self-review.2026-12-05T23-53.md`.

### Quality assessment prompts

- **Determinism:** injected clocks, derandomized Hypothesis, no real timer or wall-clock read in the added tests.
- **Isolation:** fakes at the port boundary, in-memory SQLite, an injected file store; no temporary file.
- **Speed:** pytest 36.98 s for 3538 tests; Jest 4.047 s for 930 tests.
- **Diagnostics:** assertions compare exact decimal strings, key sets, and error codes.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | Reviewer privacy scan, range mode from the merge base to `HEAD` and tree mode: PRV001 to PRV012 all 0 (generic rules; owner patterns apply in CI). The BLS key and the Claude key are read from the credential store only. |
| No unsafe subprocess or command construction | ✅ PASS | No `subprocess`, `eval`, or `exec` in the added production code. |
| Input validation at boundaries | ✅ PASS | Closed param readers return -32602; list and override files are validated on load; BLS values are matched against a decimal pattern before `Decimal`. |
| Error handling remains explicit | ✅ PASS | Specific exception types; no broad handler. |
| Configuration / path handling is safe | ⚠️ PARTIAL | Paths resolve under the user data directory. An invalid working list file is replaced by the default plus one entry when a correction is submitted (non-blocking Major finding). |
| Data boundary of the LLM request | ✅ PASS | `test_judge_payload_carries_only_description_and_merchant`; the upstream guard runs in `ClassificationRequestBuilder.build`. |
| Functional correctness of the composed feature | ❌ FAIL | Findings 1 to 4. |
| Synthetic data only | ✅ PASS | Default list, examples, and fixtures use invented names and amounts; no override table or working list file is tracked. |

---

## Research Log

No external research was required. Reviewer reproductions (scripts under the session scratch directory, not committed; the Jest reproduction file was created under `tests/desktop/renderer/`, run once through the launcher, and deleted, and `git status` is clean apart from the review artifacts):

- `probe1.py`: fallback line reuse and BLS month selection.
- `probe2.py`: duration of one default analysis run with `QUICKEN_HELPER_DATA_DIR` set to an empty scratch directory.
- `probe3.py`: stored rows after the item set changes.
- Jest reproduction: request order of `App` at start-up with a bridge that models the busy rule.

---

## Verdict

The modules meet the repository policies and their unit-level specifications, with clean toolchain runs and full coverage. The change is not ready for the child's DONE: in the composed application the judgment path cannot run, the BLS source can price a line with an earlier month than the one published for its purchase month, the report keeps rows that no current grocery item supports, and the automatic analysis is likely to make the Orders view fail its initial load. Finding 2 is local to `bls.py`. Findings 1, 3, and 4 need a remediation plan because they change a port or the start-up behavior of the view; none needs an external dependency.
