# Feature Audit: Desktop Merge Views (#49)

---

**Audit Date:** 2026-12-03
**Feature Folder:** `.dev/active/0049-desktop-merge-views`
**Base Branch:** `origin/epic/gui-modernization-integration`
**Head Branch:** `feature/desktop-merge-views-49`
**Work Mode:** `full-feature`
**Audit Type:** Initial audit (review_mode concurrent)

---

## Scope and Baseline

- **Base branch:** `origin/epic/gui-modernization-integration` (resolved `593e748bd8f5a4308be465ff10ba1ddd6b55057f`; pull request #55 targets `epic/gui-modernization-integration`)
- **Head branch/commit:** `feature/desktop-merge-views-49` (commit `9f2031661a6c4536345f1ca0575dc0c1c69d2524`; open pull request #55)
- **Merge base:** `5dc649be2ba84cd6c1b7bf3cd2ffaf980eb771e7`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-03 11:31:49 UTC at head `9f2031661a6c4536345f1ca0575dc0c1c69d2524`, merge base above) and `git diff 5dc649b..9f20316` (82 paths)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0049-desktop-merge-views/evidence/**` (Phase 0 baselines; upstream contracts, reconciliation, and fallbacks; task checks P1-T1 to P2-T6; phase gates P1 and P2; final-QC restart pass 2 at 11:27; scope check; self-review; follow-ups; regression record `value-equal-rows.2026-12-03T11-09.md`; `ac-verification.2026-12-03T11-29.md`)
  - Additional evidence: reviewer read of every production file under `desktop/renderer/merge/`, `app.tsx`, `jest.config.cjs`, the regression and source-scan tests, and `artifacts/typescript/coverage/coverage-summary.json` and `artifacts/python/coverage.json`
  - Epic constraints: `.dev/epics/gui-modernization/epic.md` D3, D4, D6, D7, D10, D11
- **Feature folder used:** `.dev/active/0049-desktop-merge-views`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (13 criteria) and `user-story.md` `## Acceptance Criteria` (9 criteria)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The `spec.md` `## Definition of Done` checklist is a template checklist, not an AC section, and is not counted.
- **Scope note:** All 22 criteria are checked at the committed head. No criterion depends on the CI result of PR #55. Upstream field names differ from the spec in several places; the spec's reconciliation rule (`## Required Upstream Payload Fields`) makes the upstream names govern, and the substitutions are recorded in `deviation-upstream-reconciliation.2026-12-03T10-38.md` and `upstream-fallbacks.2026-12-03T10-38.md` (no field ABSENT, no fallback applied).

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0049-desktop-merge-views/spec.md` — S-1 to S-13 (numbered here in source order)
- `.dev/active/0049-desktop-merge-views/user-story.md` — U-1 to U-9 (numbered here in source order)

### From spec.md

1. S-1: regression component test with value-equal bank rows at indices 0 and 1 sends `bank_index: 1` in pair, in unpair after the pair is reported, and in the reason request.
2. S-2: merge sources contain no `window.`, no `indexOf`/`findIndex` over rows, no Electron or Node built-in import; source-scan test and dependency-cruiser.
3. S-3: component tests cover load (order, parse statistics, Excel skip after QIF failure) and auto-match (request, list refresh, counts).
4. S-4: component tests cover list rendering (derived unmatched rows, Tk sort with `index` tiebreak), pair, unpair of the selected pair, reason display.
5. S-5: component tests cover the category view: tab enablement after a pair, run with summary, lists, pair, unpair by index.
6. S-6: component tests cover QIF save (all and matched only, `overwrite: true`, dialog path), normalized workbook save, and a cancelled save dialog.
7. S-7: component and hook tests cover progress, cancel and "Cancelled.", buffering before `{ task_id }`, and disabled actions while running or not `ready`.
8. S-8: `describeError` unit tests over every D4 code and unknown; view tests exercise each handled D4 path, including -32007.
9. S-9: the `## Parity Table` maps every Tk Merge and pop-out control and behavior with intentional differences recorded.
10. S-10: every new or modified TypeScript production file meets 85% line and 75% branch per file; no production file excluded.
11. S-11: dependency-cruiser clean and the TypeScript toolchain passes in one clean pass.
12. S-12: Tk modules and `tests/gui_viewers/` unchanged; the Python suite passes.
13. S-13: `MergeView` wired into the root through `MergeApiProvider`; a root component test shows the Merge view.

### From user-story.md

1. U-1: selecting the second value-equal transaction and pressing Pair, Unpair, or "Why not matched?" uses that transaction's own index; regression test.
2. U-2: load, auto-match, list display, pair, unpair, reason display through the transaction view.
3. U-3: category run, list, pair, unpair, normalized save; view enabled once a pair exists.
4. U-4: QIF save of all or matched items to the dialog-chosen path.
5. U-5: progress, cancel, and disabled actions while a task runs.
6. U-6: each handled D4 code produces an inline message.
7. U-7: parity table maps every Tk control and behavior, with differences recorded.
8. U-8: every new or modified TypeScript production file meets the `CLAUDE.md` thresholds.
9. U-9: the Tk interface and its tests are unchanged and pass.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | S-1 value-equal regression | PASS | `valueEqualRows.test.tsx`: `pair sends bank_index 1 for the second value-equal row` (`{ bank_index: 1, excel_index: 0 }`), `unpair sends bank_index 1 after the pair is reported` (`{ bank_index: 1 }`), and the reason test, which asserts `include_reasons: true` and that the shown reason is that of index 1. | `value-equal-rows.2026-12-03T11-09.md`; `final-qc-jest.2026-12-03T11-27.md` (363 passed) | The reason request carries no index because upstream replaced `explain_bank_index` with `include_reasons`; the view selects the reason by stored `index` (reconciliation rule). One test title still names `explain_bank_index` (Low, code review). Already checked |
| 2 | S-2 source scan and boundaries | PASS | `mergeSourceScan.test.ts` scans every merge source for `window`, `indexOf(`, `findIndex(`, and Electron or Node built-in specifiers, with a directory-equality test; dependency-cruiser rules `renderer-only-renderer-and-shared` and `renderer-no-node-builtins` report 0 violations. Reviewer read: the only `find` calls compare `index`. | `final-qc-typescript-static.2026-12-03T11-27.md` | Already checked |
| 3 | S-3 load and auto-match | PASS | `TransactionMatchView.test.tsx`: `load runs load_qif then load_excel and shows parse statistics and warnings`, `load skips the Excel load after a QIF load failure`, `auto-match sends run then list and shows counts`. | final-QC Jest run | Already checked |
| 4 | S-4 lists, pair, unpair, reason | PASS | `lists derive unmatched rows and sort in Tk order`, `tables show the Tk column headers`, `pair sends stored indices and refreshes`, `unpair sends the selected pair and refreshes`, `why not matched shows the reason`; `rowFormat.test.ts` index tiebreak. | final-QC Jest run | Already checked |
| 5 | S-5 category view | PASS | `MergeView.test.tsx` tab enablement tests; `CategoryMatchView.test.tsx` run with summary, lists by index, pair (`excel_index`, `qif_index`), unpair by `excel_index`. | final-QC Jest run | Already checked |
| 6 | S-6 saves | PASS | `save sends the dialog path` (`it.each` all and matched only, `overwrite: true`, target `merged_qif`, `output_path`); `save normalized workbook sends the dialog path with the default name` (`normalized_excel`); `cancelled save dialog sends no request` in both views. | final-QC Jest run | Upstream target and path names govern. Already checked |
| 7 | S-7 progress, cancel, buffering, disabling | PASS | `useSidecarTask.test.tsx` (`subscribes before invoke`, `replays progress and finished received before the task_id response`, `reports determinate and indeterminate progress`, `cancel sends task.cancel with the active task id`); view tests `shows determinate and indeterminate progress`, `cancel sends task.cancel and shows Cancelled.`, `actions disabled while a task runs or status is not ready`. | final-QC Jest run | Restart-time task resolution is outside the criterion (Medium note, code review). Already checked |
| 8 | S-8 D4 handling | PASS | `errorMessages.test.ts` `it.each` over every D4 code and unknown; `TransactionMatchView.errors.test.tsx` one test per D4 path including `busy warning keeps state` (one invoke, no retry); category D4 tests. | final-QC Jest run | Already checked |
| 9 | S-9 parity table | PASS | `spec.md` `## Parity Table` has 34 rows covering the research inventory, each difference recorded (MD9, MD10, MD13, MD14, MD16). | file read | Already checked |
| 10 | S-10 per-file coverage | PASS | All 11 new files and `app.tsx` 100% lines / 100% branches; 11 per-file entries added; `collectCoverageFrom` unchanged. | reviewer read of `coverage-summary.json`; `coverage-per-file.2026-12-03T11-27.md` | Already checked |
| 11 | S-11 toolchain clean pass | PASS | Restart pass 2: Prettier, ESLint, tsc, dependency-cruiser exit 0 with 0 findings; Jest 363 passed. | `final-qc-typescript-static.2026-12-03T11-27.md`, `final-qc-jest.2026-12-03T11-27.md` | Already checked |
| 12 | S-12 Tk unchanged, Python passes | PASS | No `.py` path in `git diff --name-only 5dc649b..HEAD`; pytest 1465 passed, 172 in `tests/gui_viewers/`, equal to Phase 0. | `git diff --name-only`; `final-qc-pytest.2026-12-03T11-27.md` | Already checked |
| 13 | S-13 root wiring | PASS | `app.tsx` wraps `MergeView` in `MergeApiProvider` with a port built from the bridge and the banner's store; `app.test.tsx` `renders the Merge view with a fake client`. | code read; final-QC Jest run | Already checked |
| 14 | U-1 own index for value-equal rows | PASS | As row 1. | as row 1 | Already checked |
| 15 | U-2 transaction view workflow | PASS | As rows 3 and 4. | final-QC Jest run | Already checked |
| 16 | U-3 category view workflow | PASS | As rows 5 and 6. | final-QC Jest run | Already checked |
| 17 | U-4 QIF save | PASS | As row 6. | final-QC Jest run | Already checked |
| 18 | U-5 progress, cancel, disabled actions | PASS | As row 7. | final-QC Jest run | Already checked |
| 19 | U-6 inline D4 messages | PASS | As row 8; messages render in the `role="alert"` region of `TaskStatusBar`. | final-QC Jest run | Already checked |
| 20 | U-7 parity table | PASS | As row 9. | file read | Already checked |
| 21 | U-8 coverage thresholds | PASS | As row 10. | `coverage-summary.json` | Already checked |
| 22 | U-9 Tk unchanged and passing | PASS | As row 12. | as row 12 | Already checked |

---

## Summary

**Overall Feature Readiness:** PASS

Every acceptance criterion is met at the reviewed head (13 spec, 9 user story), with component, hook, unit, and source-scan evidence from the final QA run and 100% line and branch coverage on every production file. No criterion depends on the CI result of PR #55.

**Criteria summary:**
- **PASS:** 22 criteria (13 spec, 9 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None.
2. Non-blocking: task resolution after a sidecar restart (FU-2; Medium in the code review) is outside the acceptance criteria.

**Assessment of the disclosed handling:**

- Upstream name reconciliation (reason request, save target and path, result fields, Excel and category fields, error detail): follows the spec rule that upstream names govern; no field was ABSENT. Acceptable.
- Test split and move of `selectionDetails` for the 500-line guidance: recorded, no new module dependency. Acceptable.
- Follow-ups FU-1 (list export, MD14) and FU-2 (task resolution on restart): recorded; FU-2's statement that the task stays cancellable is inaccurate when the restarted sidecar answers -32005 (code review).

**Recommended follow-up verification steps:**

1. Confirm the CI checks of PR #55 at the CI green gate.
2. Schedule FU-2 with the corrected description before child (6) packaging.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files; all 22 were already checked at the committed head.
- No criterion was newly checked off by this review, and no source file was edited.

### AC Status Summary

- Source: `.dev/active/0049-desktop-merge-views/spec.md`, `.dev/active/0049-desktop-merge-views/user-story.md`
- Total AC items: 22 (13 spec, 9 user story)
- Checked off (delivered): 22 (13 spec, 9 user story)
- Remaining (unchecked): 0
- Items remaining: none

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0049-desktop-merge-views/spec.md` | 13 | 13 | 0 | Checkbox-backed. |
| `.dev/active/0049-desktop-merge-views/user-story.md` | 9 | 9 | 0 | Checkbox-backed. |
