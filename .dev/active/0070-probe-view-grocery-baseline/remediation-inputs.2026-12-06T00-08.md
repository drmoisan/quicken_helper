# Remediation Inputs: probe-view-grocery-baseline (#70)

Review-Verdict: REMEDIATION_REQUIRED
Remediation-Path: full
Remediation-Mode: proportionate

- Base: `origin/epic/all-in-one-helper-integration` (merge base `31e0ea028d6401993e8132d82cf971756691e0bc`)
- Reviewed head: `6cb664db43bae4c7db3b4328f7820f8a1377f6dc` (code head `87c168720380a163435b4ec2fc5fa786798802ff`)
- Review artifacts:
  - `.dev/active/0070-probe-view-grocery-baseline/policy-audit.2026-12-06T00-08.md`
  - `.dev/active/0070-probe-view-grocery-baseline/code-review.2026-12-06T00-08.md`
  - `.dev/active/0070-probe-view-grocery-baseline/feature-audit.2026-12-06T00-08.md`

Four findings, all autonomous. The full path applies because three of them have design scope: they change a port, the start-up behavior of a view, or a file outside the branch diff.

## Blocking Findings

### Finding 1: grocery-judgment-unreachable-in-app

- Severity: Blocker
- Files: `quicken_helper/grocery/analysis.py` (`GroceryAnalysisService.run`, stored-line reuse), `quicken_helper/grocery/item_source.py` (`_eligibility`), `quicken_helper/sidecar/handlers_grocery.py` (`loaded_transactions`), `desktop/renderer/grocery/groceryState.ts` (`applyStatus`), tests under `tests/grocery/`, `tests/sidecar/`, and `tests/desktop/renderer/grocery/`
- Description: `App` always mounts the Grocery Report view, which starts `grocery.analysis.run` once, on the first ready status. No QIF is loaded at that time, so the item source gives no eligibility handle and `ClaudeGroceryJudge.judge` returns the fallback (necessary, low confidence) without a request. The run stores that line for the current list version and every later run reuses it, so the item is never judged, even with a handle and a stored API key. The view sends no `reanalyze` and starts no second run. A fallback caused by a missing key or an `LlmFailure` is equally permanent until the list version changes. Reviewer reproduction: a run without a handle stores `necessary`, `Judgment`, flags `review` and `low_confidence`; a second run with a handle analyzes 0 items and calls the judge 0 times.
- Resolution: (a) do not reuse a stored line whose judgment was a fallback, so a later run asks again, as the comment in `line_analysis.py` states; (b) make a run with a usable eligibility handle reachable in the application. For (b) the planner selects one binding: build the handle without a loaded QIF from the stored categorizer result (the reconciliation record names a sanctioned upstream constructor as the alternative to the loaded transaction), or start a further run after a QIF load. The second binding changes PD-OD-14 and the "once on open" rule of FR-33, which is a spec change that needs a recorded decision; prefer the first unless the planner records why it is not possible. Add a service test (fallback line, then a run with a handle calls the judge and stores the judged class) and an application-level or handler-level test that a judgment request is sent in the delivered wiring.
Remediability: autonomous
Remediability-Evidence: The service, the item source, the judge, and their fakes are in the repository; part (a) is a local change in the analysis service, and part (b) has one binding that keeps every spec criterion unchanged and can be tested with the existing in-memory harness and fake model client.
Finding-Scope: design

### Finding 2: bls-cache-returns-earlier-month

- Severity: Major
- Files: `quicken_helper/grocery/bls.py` (`BlsPriceSource.lookup`, `_best_cached`), `tests/grocery/test_grocery_bls.py`
- Description: `lookup` returns the latest cached month at or before the purchase month without a request when that entry is younger than the refresh age. A cached earlier month therefore prices a later purchase month whose value is published. Reviewer reproduction: with 2026-M01 = 3.00 and 2026-M03 = 4.00 published, a January lookup followed by a March lookup returns period `2026-01` and 3.00 for both, with one request.
- Resolution: return a cached entry without a request only when its period is the purchase month, or when a request made within the refresh age already showed that no later month at or before the purchase month is published; otherwise request the series and cache the selected period. Keep the fallback to the cache on a failed request. Add a test with two purchase months of one series and a test that an unpublished purchase month does not cause a request per item inside the refresh age.
Remediability: autonomous
Remediability-Evidence: The defect and its fix are inside `bls.py`; the existing tests use an injected opener, clock, and in-memory repository, so the corrected selection can be verified locally without the network.
Finding-Scope: contained

### Finding 3: stale-grocery-rows-in-report

- Severity: Major
- Files: `quicken_helper/grocery/ports.py` (`GroceryRepository`), `quicken_helper/grocery/repository.py` (`SqlGroceryRepository`), `quicken_helper/grocery/analysis.py` (`run`), `quicken_helper/grocery/report.py` (`_status`), `tests/grocery/grocery_fakes.py`, tests under `tests/grocery/`
- Description: the repository only upserts. When an item leaves the grocery set and its transaction is stored again, its row stays and `report._status` reports `mismatch` for a correct transaction. When an order is paired with another transaction, the old summary stays without rows and the report totals count the purchase twice. When an order is unpaired, its rows and summary stay in the report. `reanalyze` corrects none of these. Reviewer reproduction: subtotal 3.00 with status `mismatch` and two item rows after one of two items left the set; totals 6.00 for one 3.00 purchase after a changed transaction key.
- Resolution: add a delete operation to the `GroceryRepository` port and its SQL and fake implementations, and make `run` reconcile the stored state of the analyzed range with the current item set: remove item rows of a stored transaction that are not in its new line set, and remove summaries and rows that no current item of the range supports, in the same transaction as the upsert where they concern one transaction key. Add service tests for the three cases and a repository test for the delete.
Remediability: autonomous
Remediability-Evidence: The port, both implementations, and the report are in the branch diff; the three cases reproduce against the committed fakes and in-memory SQLite, so the fix can be written and verified locally.
Finding-Scope: design

### Finding 4: startup-analysis-busies-sidecar

- Severity: Major
- Files: `desktop/renderer/grocery/groceryState.ts`, `desktop/renderer/grocery/GroceryReportView.tsx`, `desktop/renderer/app.tsx`, `desktop/renderer/orders/OrdersView.tsx` (outside the branch diff), `tests/desktop/renderer/app.test.tsx`
- Description: on the first ready status the Grocery Report view sends `grocery.analysis.run` in the commit in which the Orders view sends `orders.list`; the Orders view sends `orders.match.list` only after the first answer, and the dispatcher answers -32007 to it while the analysis task is registered. The Orders view shows the busy warning and does not retry. The request order was reproduced with `App` and the committed fake bridge. One default analysis run on an empty store took 13 ms to 85 ms. The collision was not observed in a running Electron application; it is likely on a cold start.
- Resolution: the planner selects one approach and records it: start the automatic analysis only after the start-up reads of the other views were answered, or make the Orders start-up load wait and retry after -32007 as the grocery view does for its report request, or start the analysis only when the user opens the report. Also treat -32007 for the analysis start as waiting (code review Minor). Add an `App`-level test with a bridge that answers -32007 to non-control methods from the acceptance of `grocery.analysis.run` until its `task.finished`, asserting that no view shows a busy error after start-up.
Remediability: autonomous
Remediability-Evidence: The views, the reducers, and the fake bridge are in the repository, and the reviewer reproduction shows the request order in Jest without Electron; the fix and its test need no external service or CI run.
Finding-Scope: design

## Non-Blocking Notes (not remediation items)

- Invalid working list file: the active copy is always the shipped default because the list store is built per request, and a correction then overwrites the user's file (Major, FR-17; recommended for the same cycle).
- Cancellation is checked only in the storing loop of `GroceryAnalysisService.run` (Minor).
- `invariants-privacy.2026-12-05T23-52.md` check 4 records 0 matches of `float`; six non-money matches exist (Minor).
- The BLS period of a line is not in the report item (Minor).
- `CLAUDE.md` `## Architecture` does not list the `grocery` package (Info).
- `desktop/shared/protocol/v1-methods.ts` has 784 logical lines (advisory tier).
- Pending integration CI, non-blocking under `child_ci: integration_only`: `Privacy scan` with owner patterns (acceptance criterion S-25 stays unchecked), `Desktop packaging smoke` for the grocery data file, and `Postgres integration (Linux)` for the grocery migrations. If the orchestrator counts one of these as a finding, its class is `awaiting_ci`.
