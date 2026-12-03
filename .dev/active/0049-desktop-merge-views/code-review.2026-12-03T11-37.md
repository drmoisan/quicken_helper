# Code Review: Desktop Merge Views (#49)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0049-desktop-merge-views`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 49.
**Base Branch:** `origin/epic/gui-modernization-integration` (merge base `5dc649be2ba84cd6c1b7bf3cd2ffaf980eb771e7`)
**Head Branch:** `feature/desktop-merge-views-49` (reviewed head `9f2031661a6c4536345f1ca0575dc0c1c69d2524`; open pull request #55)
**Review Type:** Initial review (review_mode concurrent)

---

## Executive Summary

The branch adds the React Merge views of epic #44 under `desktop/renderer/merge/` (11 production files, 2,174 logical lines), 15 test files and one shared fake under `tests/desktop/renderer/merge/`, one test in `tests/desktop/renderer/app.test.tsx`, the root wiring in `desktop/renderer/app.tsx`, and 11 per-file threshold entries in `jest.config.cjs`. The review covers the full diff `5dc649b..9f20316` (82 paths). Evidence reviewed: every production file in full; the regression, source-scan, hook, and D4 tests; the final-QC records of restart pass 2 (11:27 UTC); the upstream reconciliation, fallback, test-split, and follow-up records; `artifacts/typescript/coverage/coverage-summary.json` (1141/1141 lines, 569/569 branches); and `artifacts/pr_context.summary.txt` (generated 2026-12-03 11:31:49 UTC at the reviewed head).

**What changed:**
- Port and hook: `mergeApi.ts` (port, provider, `useMergeApi`, `useMergeStatus` over the shell status store, `callMethod` mapping a rejected call to -32603); `useSidecarTask.ts` (subscribe before invoke, buffer and replay, MD18 lifetime subscription, cancel, and the shared `createActionRunner`).
- Pure logic: `rowFormat.ts`, `errorMessages.ts`, `transactionMatchReducer.ts`, `categoryMatchReducer.ts`.
- Components: `IndexedRowTable.tsx`, `TaskStatusBar.tsx`, `TransactionMatchView.tsx`, `CategoryMatchView.tsx`, `MergeView.tsx`; root wiring in `app.tsx`.

**Top 3 risks:**
1. An in-flight task never resolves when the sidecar restarts, and a cancel answered with -32005 is ignored without ending the local task, so the view stays disabled until reload (Medium; recorded as FU-2, but the follow-up's statement that the task "does stay cancellable" is not accurate for this case).
2. The two views track `running` separately; while a transaction task runs, the category view's controls stay enabled, and the sidecar's -32007 busy reply is the only guard (Low; handled and tested as a warning).
3. Upstream name reconciliation changes the reason request from an index parameter to `include_reasons: true` plus a client-side lookup by `index`; index addressing is preserved, but one test title still names `explain_bank_index` (Low).

**PR readiness recommendation:** **Ready** — no blocking finding. CI on PR #55 is pending at review time and is confirmed by the orchestrator's CI green gate.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Medium | `desktop/renderer/merge/useSidecarTask.ts` | `cancel` (lines 155-164); `start` (lines 119-153) | The hook resolves a task only on `task.finished` or an `invoke` failure. If the sidecar restarts (D8) during a task, no `task.finished` arrives for the old `task_id`. Cancel then sends `task.cancel` to the new process, which answers -32005; the hook returns `null` and leaves `active.current` set, so `runAction` never dispatches `taskEnded`, `running` stays true, and every control of that view stays disabled until the renderer reloads. `follow-ups.2026-12-03T11-24.md` FU-2 records the restart gap but states that the task "does stay cancellable", which does not hold here. The spec D4 row "-32005 ignored on cancel" governs the message, not the local task state, and the spec does not cover restart, so this is not an AC failure. | Before child (6) packaging: when `task.cancel` returns -32005 for the active task, finish it locally as `cancelled`; or fail the active task when the status store leaves `ready` for `restarting` or `fatal`. Add a hook test for each. Correct the FU-2 wording. | A user-visible stall with no in-app recovery after a sidecar crash during a long load. | Code read; `useSidecarTask.test.tsx` `cancel ignores task_not_found` (asserts `null`, does not assert task state); `follow-ups.2026-12-03T11-24.md` |
| Low | `desktop/renderer/merge/transactionMatchReducer.ts`; `categoryMatchReducer.ts` | `needsRefresh` field | Both reducers set `needsRefresh: true` on -32602 and clear it on `listLoaded`, but no production code reads it; the list re-request is made by `createActionRunner.handleError`. The field is dead state that suggests a second refresh mechanism. | Remove the field, or drive the re-request from it and drop the call in `handleError`. | Keeps one source of truth for the -32602 behavior. | Grep `needsRefresh` over `desktop/`: written in 2 reducers, read nowhere outside tests |
| Low | `desktop/renderer/merge/MergeView.tsx`; `TransactionMatchView.tsx`; `CategoryMatchView.tsx` | per-view `running` state | Each view has its own reducer `running` flag and its own `useSidecarTask`. While a transaction task runs, the user can switch to the Categories tab (when enabled) and start a category action; the sidecar returns -32007 and the view shows the busy warning. The spec line "Every action control is disabled while a task runs" is satisfied per view. | Optional: lift a shared `busy` flag into `MergeView` and pass it to both views. | Avoids a predictable busy warning. | Code read; `CategoryMatchView.test.tsx` `busy warning keeps state` |
| Low | `tests/desktop/renderer/merge/valueEqualRows.test.tsx` | line 96 | The title `why not matched sends explain_bank_index 1` does not match the assertion, which checks `include_reasons: true` (the reconciled upstream mechanism) and that the shown reason is that of index 1. | Rename to state the reconciled behavior, for example `why not matched shows the reason of bank index 1`. | Test titles are the documentation of intent. | Code read; `deviation-upstream-reconciliation.2026-12-03T10-38.md` |
| Info | `desktop/renderer/merge/TransactionMatchView.tsx` | `explain` (lines 190-207) | The reason request fetches the full list with reasons and dispatches it as `listLoaded`, which also refreshes the tables. The reason is located with `find` by protocol `index`, not by value, so MD4 holds. | None. | Reconciled with the upstream contract (`include_reasons`, `nonmatch_reason`). | `upstream-fallbacks.2026-12-03T10-38.md` |
| Info | `desktop/renderer/merge/CategoryMatchView.tsx` | component state | Category lists and selections persist after the transaction view reloads files; the Categories tab is disabled while the new list has no pair, and the stale category list remains until Run is pressed again. | Optional: reset the category view when the Excel path or load changes. | Minor stale display; no request uses a stale index without a sidecar check (-32602 path covers it). | Code read |
| Info | `desktop/renderer/merge/*` | file names | PascalCase and camelCase file names follow the spec inventory; `typescript.md` prefers kebab-case and the sibling shell modules use kebab-case. Recorded in the plan's open questions. | None for this feature. | Recorded deviation. | `deviation-upstream-reconciliation.2026-12-03T10-38.md` last row |
| Info | `.dev/active/0049-desktop-merge-views/evidence/qa-gates/scope-check.2026-12-03T11-28.md` | Untracked additions | The record states that no `.claude/agent-memory/` path changed; the commit adds `.claude/agent-memory/atomic-executor/MEMORY.md` and `project_ts_test_fs_reads_no_suppression.md`. Neither is a push-down manifest key. | None. | The scope check predates the commit. | `git diff --name-only 5dc649b..HEAD -- .claude` |
| Info | PR #55 | CI | No check had reported at review time (`statusCheckRollup` empty). | Confirm at the CI green gate. | Concurrent review mode. | `gh pr view 55` |

---

## Detailed Review Notes

### Index addressing (D3, MD4)

- Selections are numbers (`selectedBankIndex`, `selectedExcelIndex`, `selectedPair`), table rows are keyed by `index`, and every request sends the stored index unchanged. Pair rows are keyed by bank index (transactions) and Excel index (categories); a pair is identified by either side because the registry is one-to-one.
- `applyList` drops a selection whose index no longer qualifies (a paired row in an unmatched selection, or a pair that no longer exists), meeting the spec invariant.
- `valueEqualRows.test.tsx` drives the Tk defect scenario through the real view and the fake port and asserts `bank_index: 1` in pair and unpair and the index-1 reason.

### Task hook

- Subscription precedes `invoke`; notifications with unknown `task_id` are buffered on the active task and replayed in arrival order after the response; notifications of other tasks are dropped. `finish` guards against a replaced task. The callbacks are stable (`useCallback` chains with stable dependencies), so the MD18 lifetime subscription keeps a valid listener.
- Unmount unsubscribes the active task's subscription. With an MD18 bridge that returns no unsubscribe function, the listener stays registered after unmount, which MD18 accepts; it ignores notifications because `active.current` is null.
- See the Medium finding for the restart case.

### Views

- Load (MD7), Auto-match (MD15), Save (MD9, `overwrite: true`, dialog path), and Category Save (`normalized_excel`, default `<stem>_normalized.xlsx`) follow the spec with reconciled names.
- Enablement selectors gate every control on `ready`, `!running`, and `!fatal`; Load also requires both paths.
- `app.tsx` builds the port once per mount from the bridge and the banner's existing status store, so no second status listener exists; the view is omitted when the bridge is absent.

### Typed-Python review

No `.py` file is in the diff. The Python regression pass (Black, Ruff, Pyright clean; pytest 1465 passed, 172 in `tests/gui_viewers/`) matches Phase 0.

---

## File Size Advisory

No covered file in the diff is at or above 700 logical lines; the largest production file is `desktop/renderer/merge/TransactionMatchView.tsx` at 426 and the largest test file `tests/desktop/renderer/merge/TransactionMatchView.test.tsx` at 498. No Warning row applies. `config/file-size-baseline.json` is not changed.

---

## Verdict

No blocking finding. One Medium, three Low, and five Info notes are non-blocking. Recommendation: proceed to merge after the CI green gate; address the Medium note (task resolution after a sidecar restart) in a follow-up before child (6) packaging.
