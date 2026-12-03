# Code Review: Desktop Merge Views (#49)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0049-desktop-merge-views`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 49.
**Base Branch:** `origin/epic/gui-modernization-integration` (merge base `593e748bd8f5a4308be465ff10ba1ddd6b55057f`)
**Head Branch:** `feature/desktop-merge-views-49` (reviewed head `7a1b04a4bc79dbc5030f643188e9be93423a21d2`; open pull request #55)
**Review Type:** Re-audit at the exit of remediation cycle 1 (light; merge conflicts MC-1 and MC-2), review_mode concurrent

---

## Executive Summary

The review covers the full diff `593e748..7a1b04a` (92 paths). Relative to the prior reviewed head `9f20316`, the branch now contains the merge commit `7a1b04a` (parents `e4367f0`, `593e748`), which brings in the issue #48 Convert view and resolves the two fan-in conflicts. Against the new merge base, the production diff is the 11 Merge files under `desktop/renderer/merge/` (unchanged from the prior review), the Merge additions to `desktop/renderer/app.tsx`, and the `mergeProductionFiles` list in `jest.config.cjs`. Evidence reviewed: the diff of the three resolved files, `task-check.L-T3.2026-12-03T11-45.md`, the four `merge-conflict-*.2026-12-03T11-47.md` gate records, `artifacts/typescript/coverage/coverage-summary.json` (1485/1485 lines, 867/867 branches, 46 files), a conflict-marker scan, and the CI status rollup of PR #55.

**What changed in this cycle:**
- `desktop/renderer/app.tsx` (MC-1): both import sets kept; the root renders the status banner, `<ConvertViewHost />`, and the conditional `MergeApiProvider`/`MergeView` block, in that order.
- `jest.config.cjs` (MC-2): `mergeProductionFiles` after `convertViewProductionFiles`; `perFileThresholds` spreads all three lists.
- `tests/desktop/renderer/app.test.tsx`: the listener-count assertion moved from 1 to 2 with a comment naming the shared status store and the Convert adapter.

**Top 3 risks:**
1. Carried forward: an in-flight task never resolves when the sidecar restarts, and a cancel answered with -32005 leaves the view disabled (Medium; FU-2 understates it).
2. New, Info: the adjusted root assertion counts all bridge status listeners, so it no longer isolates the MD19 property that the Merge port reuses the banner's store; a regression that adds a Merge-owned listener while the Convert adapter drops its own would pass.
3. Carried forward: the two Merge views track `running` separately; the sidecar's -32007 reply is the only cross-view guard (Low).

**PR readiness recommendation:** **Ready** — no blocking finding. Two of four CI jobs on PR #55 have completed with success; the other two are in progress and are confirmed by the orchestrator's CI green gate.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Medium | `desktop/renderer/merge/useSidecarTask.ts` | `cancel`; `start` | Carried forward unchanged from `code-review.2026-12-03T11-37.md`: after a sidecar restart (D8) no `task.finished` arrives for the old `task_id`; cancel then receives -32005, the hook returns `null`, `active.current` stays set, and the view's controls stay disabled until reload. FU-2 states the task "does stay cancellable", which does not hold here. Not an AC failure. | Before child (6) packaging: finish the active task locally on a -32005 cancel reply, or fail it when the status leaves `ready`; add hook tests; correct the FU-2 wording. | User-visible stall with no in-app recovery. | Code read (prior review); file unchanged in cycle 1 |
| Low | `desktop/renderer/merge/transactionMatchReducer.ts`; `categoryMatchReducer.ts` | `needsRefresh` field | Carried forward: the field is written and never read by production code. | Remove it or drive the re-request from it. | One source of truth for the -32602 behavior. | Prior review Grep |
| Low | `desktop/renderer/merge/MergeView.tsx`; view components | per-view `running` state | Carried forward: a category action can start while a transaction task runs; the sidecar answers -32007, shown as a busy warning. | Optional: a shared `busy` flag in `MergeView`. | Avoids a predictable busy warning. | Prior review code read |
| Low | `tests/desktop/renderer/merge/valueEqualRows.test.tsx` | line 96 | Carried forward: the title `why not matched sends explain_bank_index 1` does not match the assertion (`include_reasons: true`, reason of index 1). | Rename the test. | Titles document intent. | Prior review code read |
| Info | `tests/desktop/renderer/app.test.tsx` | `renders the Merge view with a fake client`, final assertion | New in cycle 1: `expect(api.statusListeners.size).toBe(2)` counts the shared store's listener and the Convert adapter's listener together. The MD19 property (the Merge port does not add a listener of its own) is still true at the head, but the assertion now depends on Convert internals and would not detect a Merge-owned listener if the Convert adapter's subscription changed. The comment states the reason, and the change is test-only as L-T3 required. | Optional: assert MD19 directly, for example by rendering with an explicit `statusStore` prop and checking that the Merge port reads that store, or by counting listeners with the Convert host absent. | Keeps the root test independent of a sibling view's subscription count. | Reviewer diff `593e748..HEAD -- tests/desktop/renderer/app.test.tsx`; `task-check.L-T3.2026-12-03T11-45.md` |
| Info | `desktop/renderer/app.tsx` | `App` render | The Merge block renders only when a status store and a bridge exist; `<ConvertViewHost />` renders unconditionally, as on the integration side. The order (banner, Convert, Merge) follows the MC-1 required resolution. | None. | Resolution matches the remediation input. | Reviewer diff of `app.tsx` |
| Info | `artifacts/pr_context.summary.txt` | — | The PR context artifacts predate the merge commit and name the earlier merge base `5dc649b`. The review uses `git diff 593e748..HEAD` as the scope source. | None. | Delegation instruction. | `git log --format='%H %P' -1` |
| Info | PR #55 | CI | At review time `Workflow lint` and `quality-checks7 / Python 3.13 static` report pass at `7a1b04a`; `desktop / TypeScript toolchain` and `quality-checks7 / Code Quality & Tests (3.13)` are in progress. | Confirm at the CI green gate. | Concurrent review mode. | `gh pr checks 55` |

---

## Detailed Review Notes

### Merge resolution (MC-1, MC-2)

- `app.tsx`: the diff against `593e748` adds exactly the issue #49 lines (imports of `createMergeApi`, `MergeApiProvider`, `type MergeApi`, `MergeView`; `useMergePort`; the conditional Merge block; the doc-comment update). The issue #48 import and `<ConvertViewHost />` are context lines, so no integration-side line was lost.
- `jest.config.cjs`: the diff adds the `mergeProductionFiles` list with its comment and changes only the spread in `perFileThresholds`; the `convertViewProductionFiles` list is a context line. The merge-conflict Jest run reports all 46 per-file entries at 100% / 100%, which shows the thresholds apply to the Convert and Merge files together.
- Conflict markers: `grep -rln '<<<<<<<\|>>>>>>>\|^=======$' desktop tests jest.config.cjs` returns no file.

### Test adjustment (L-T3)

- First run: one failure (listener count 2, expected 1); cause recorded as the Convert adapter's direct `onStatus` subscription. Production code was not changed; the two Convert-side root tests passed unchanged. See the Info row on the assertion's specificity.

### Feature content

- Unchanged since `9f20316`; the detailed notes on index addressing (D3, MD4), the task hook, and the views in `code-review.2026-12-03T11-37.md` still apply.

### Typed-Python review

No `.py` file is in the diff. The Python regression pass (Black, Ruff, Pyright clean; pytest 1465 passed) matches Phase 0, and CI `quality-checks7 / Python 3.13 static` passed at the head.

---

## File Size Advisory

No covered file in the diff is at or above 700 logical lines. Of the 29 added or modified covered files, the largest test file is `tests/desktop/renderer/merge/TransactionMatchView.test.tsx` at 498 and the largest production file is `desktop/renderer/merge/TransactionMatchView.tsx` at 426. No Warning row applies. `config/file-size-baseline.json` is not changed.

---

## Verdict

No blocking finding. MC-1 and MC-2 are resolved as the remediation inputs required. One Medium, three Low, and four Info notes are non-blocking. Recommendation: proceed to merge after the CI green gate; address the Medium note (task resolution after a sidecar restart) in a follow-up before child (6) packaging.
