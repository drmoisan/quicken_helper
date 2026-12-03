# Feature Audit: Desktop Merge Views (#49)

---

**Audit Date:** 2026-12-03
**Feature Folder:** `.dev/active/0049-desktop-merge-views`
**Base Branch:** `origin/epic/gui-modernization-integration`
**Head Branch:** `feature/desktop-merge-views-49`
**Work Mode:** `full-feature`
**Audit Type:** Re-audit at the exit of remediation cycle 1 (light; merge conflicts MC-1 and MC-2), review_mode concurrent

---

## Scope and Baseline

- **Base branch:** `origin/epic/gui-modernization-integration` (resolved `593e748bd8f5a4308be465ff10ba1ddd6b55057f`; pull request #55 targets `epic/gui-modernization-integration`)
- **Head branch/commit:** `feature/desktop-merge-views-49` (merge commit `7a1b04a4bc79dbc5030f643188e9be93423a21d2`, parents `e4367f0` and `593e748`; open pull request #55, `mergeable: MERGEABLE`)
- **Merge base:** `593e748bd8f5a4308be465ff10ba1ddd6b55057f`
- **Evidence sources:**
  - Primary: reviewer diff `git diff 593e748..HEAD` (92 paths). `artifacts/pr_context.summary.txt` predates the merge and names the earlier merge base `5dc649b`, so it is used only for the unchanged feature content.
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt` (pre-merge)
  - Feature evidence: `remediation-inputs.2026-12-03T11-46.md` (light fix tasks L-T1 to L-T5 checked); `evidence/other/task-check.L-T3.2026-12-03T11-45.md`; `evidence/qa-gates/merge-conflict-{typescript-static,jest,python-static,pytest}.2026-12-03T11-47.md`; the prior evidence set listed in `feature-audit.2026-12-03T11-37.md`
  - Additional evidence: reviewer read of `artifacts/typescript/coverage/coverage-summary.json` (11:46:52 UTC; 46 files, 1485/1485 lines, 867/867 branches) and `artifacts/python/coverage.json`; conflict-marker scan; `gh pr view 55` and `gh pr checks 55`
  - Epic constraints: `.dev/epics/gui-modernization/epic.md` D3, D4, D6, D7, D10, D11
- **Feature folder used:** `.dev/active/0049-desktop-merge-views`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (13 criteria) and `user-story.md` `## Acceptance Criteria` (9 criteria)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The six unchecked lines at `spec.md` lines 282-287 belong to the `## Definition of Done` template checklist, not to an AC section, and are not counted.
- **Scope note:** The cycle changed only `desktop/renderer/app.tsx`, `jest.config.cjs`, and `tests/desktop/renderer/app.test.tsx` relative to the pre-merge feature content. Each criterion was re-evaluated against the merge-conflict gate run on the combined tree (55 suites, 572 tests passed), which includes every test cited in the prior audit. No criterion depends on the CI result of PR #55.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0049-desktop-merge-views/spec.md` — S-1 to S-13 (numbered here in source order)
- `.dev/active/0049-desktop-merge-views/user-story.md` — U-1 to U-9 (numbered here in source order)

### From spec.md

1. S-1: regression component test with value-equal bank rows at indices 0 and 1 sends `bank_index: 1` in pair, in unpair after the pair is reported, and in the reason request.
2. S-2: merge sources contain no `window.`, no `indexOf`/`findIndex` over rows, no Electron or Node built-in import; source-scan test and dependency-cruiser.
3. S-3: component tests cover load and auto-match.
4. S-4: component tests cover list rendering, pair, unpair of the selected pair, reason display.
5. S-5: component tests cover the category view.
6. S-6: component tests cover QIF save, normalized workbook save, and a cancelled save dialog.
7. S-7: component and hook tests cover progress, cancel, buffering, and disabled actions.
8. S-8: `describeError` unit tests over every D4 code and unknown; view tests exercise each handled D4 path.
9. S-9: the `## Parity Table` maps every Tk Merge and pop-out control and behavior.
10. S-10: every new or modified TypeScript production file meets 85% line and 75% branch per file; no production file excluded.
11. S-11: dependency-cruiser clean and the TypeScript toolchain passes in one clean pass.
12. S-12: Tk modules and `tests/gui_viewers/` unchanged; the Python suite passes.
13. S-13: `MergeView` wired into the root through `MergeApiProvider`; a root component test shows the Merge view.

### From user-story.md

1. U-1: value-equal transaction uses its own index for Pair, Unpair, and "Why not matched?".
2. U-2: transaction view workflow.
3. U-3: category view workflow.
4. U-4: QIF save of all or matched items.
5. U-5: progress, cancel, and disabled actions.
6. U-6: inline D4 messages.
7. U-7: parity table.
8. U-8: per-file coverage thresholds.
9. U-9: Tk interface and tests unchanged and passing.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | S-1 value-equal regression | PASS | `valueEqualRows.test.tsx` unchanged since the prior audit and passing in the combined run. | `merge-conflict-jest.2026-12-03T11-47.md` (572 passed) | Already checked |
| 2 | S-2 source scan and boundaries | PASS | `mergeSourceScan.test.ts` passes; dependency-cruiser 0 violations over 56 modules. Merge sources unchanged. | `merge-conflict-typescript-static.2026-12-03T11-47.md` | Already checked |
| 3 | S-3 load and auto-match | PASS | `TransactionMatchView.test.tsx` load and auto-match tests pass. | combined Jest run | Already checked |
| 4 | S-4 lists, pair, unpair, reason | PASS | List, pair, unpair, and reason tests pass; `rowFormat.test.ts` index tiebreak. | combined Jest run | Already checked |
| 5 | S-5 category view | PASS | `MergeView.test.tsx` and `CategoryMatchView.test.tsx` pass. | combined Jest run | Already checked |
| 6 | S-6 saves | PASS | Save, normalized save, and cancelled-dialog tests pass. | combined Jest run | Already checked |
| 7 | S-7 progress, cancel, buffering, disabling | PASS | `useSidecarTask.test.tsx` and view progress/cancel tests pass. | combined Jest run | Restart case is outside the criterion (Medium, code review). Already checked |
| 8 | S-8 D4 handling | PASS | `errorMessages.test.ts` and `TransactionMatchView.errors.test.tsx` pass. | combined Jest run | Already checked |
| 9 | S-9 parity table | PASS | `spec.md` `## Parity Table` unchanged (34 rows). | file read | Already checked |
| 10 | S-10 per-file coverage | PASS | All 11 Merge files 100% / 100%; `app.tsx` 20/20 lines, 14/14 branches; 46 entries none below 100%; `mergeProductionFiles` combined into `perFileThresholds`; `collectCoverageFrom` unchanged. | reviewer read of `coverage-summary.json`; `merge-conflict-jest.2026-12-03T11-47.md` | Already checked |
| 11 | S-11 toolchain clean pass | PASS | Prettier, ESLint, tsc, dependency-cruiser exit 0 with 0 findings; Jest 572 passed, on the resolved tree in one pass. | `merge-conflict-typescript-static.2026-12-03T11-47.md`, `merge-conflict-jest.2026-12-03T11-47.md` | Already checked |
| 12 | S-12 Tk unchanged, Python passes | PASS | No `.py` path in `git diff --name-only 593e748..HEAD`; pytest 1465 passed; CI `quality-checks7 / Python 3.13 static` passed at `7a1b04a`. | `git diff --name-only`; `merge-conflict-pytest.2026-12-03T11-47.md` | Already checked |
| 13 | S-13 root wiring | PASS | `app.tsx` keeps `MergeView` inside `MergeApiProvider` beside `<ConvertViewHost />`; `app.test.tsx` `renders the Merge view with a fake client` passes against the combined root (listener assertion adjusted to 2; Info note in the code review). | reviewer diff of `app.tsx` and `app.test.tsx`; `task-check.L-T3.2026-12-03T11-45.md` | Already checked |
| 14 | U-1 own index for value-equal rows | PASS | As row 1. | as row 1 | Already checked |
| 15 | U-2 transaction view workflow | PASS | As rows 3 and 4. | combined Jest run | Already checked |
| 16 | U-3 category view workflow | PASS | As rows 5 and 6. | combined Jest run | Already checked |
| 17 | U-4 QIF save | PASS | As row 6. | combined Jest run | Already checked |
| 18 | U-5 progress, cancel, disabled actions | PASS | As row 7. | combined Jest run | Already checked |
| 19 | U-6 inline D4 messages | PASS | As row 8. | combined Jest run | Already checked |
| 20 | U-7 parity table | PASS | As row 9. | file read | Already checked |
| 21 | U-8 coverage thresholds | PASS | As row 10. | `coverage-summary.json` | Already checked |
| 22 | U-9 Tk unchanged and passing | PASS | As row 12. | as row 12 | Already checked |

---

## Summary

**Overall Feature Readiness:** PASS

Every acceptance criterion is met at the merge head `7a1b04a` (13 spec, 9 user story). The fan-in merge conflicts MC-1 and MC-2 are resolved as the remediation inputs required, and the full TypeScript and Python gates pass on the combined tree. No criterion depends on the CI result of PR #55.

**Criteria summary:**
- **PASS:** 22 criteria (13 spec, 9 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None.
2. Non-blocking: task resolution after a sidecar restart (FU-2; Medium in the code review) is outside the acceptance criteria.

**Assessment of the disclosed handling:**

- MC-1 and MC-2 resolutions: match the required resolutions; no integration-side line lost; no conflict marker left. Acceptable.
- L-T3 test adjustment: test-only, with the cause recorded; the assertion is less specific to MD19 than before (Info). Acceptable.
- Prior recorded deviations (upstream name reconciliation, test split, file naming): unchanged. Acceptable.

**Recommended follow-up verification steps:**

1. Confirm `desktop / TypeScript toolchain` and `quality-checks7 / Code Quality & Tests (3.13)` of PR #55 at the CI green gate.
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
