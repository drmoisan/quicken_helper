# Scope Check (Issue #49)

Timestamp: 2026-12-03T11-24
Command: git merge-base origin/epic/gui-modernization-integration HEAD (BASE = 5dc649b); git diff --name-status BASE; git status --porcelain --untracked-files=all; git diff --name-only BASE -- <Tk paths>; git status --porcelain -- <Tk paths>; git diff --name-only BASE -- '*.py' contracts/ desktop/shared/ desktop/preload/ desktop/main/ package-lock.json; git diff BASE -- package.json; Grep of new and modified files for suppression tokens; wc -l
EXIT_CODE: 0
Output Summary: The changed paths outside FEATURE are the 11 production files, the 15 test files (the 14 of `## Execution Terms` plus the test-split file), ROOT, ROOT_TEST, and JEST_CONFIG. The Tk-path diff and its porcelain status are empty. The Python, contract, upstream-layer, and lock diff is empty, and the `package.json` diff is empty. No suppression token appears, and every new file is below 500 logical lines.

## Tracked changes from BASE (`git diff --name-status BASE`)

| Status | Path |
|---|---|
| M | .dev/active/0049-desktop-merge-views/plan.2026-12-03T01-04.md (FEATURE) |
| M | .dev/active/0049-desktop-merge-views/spec.md (FEATURE; AC check-offs only) |
| M | .dev/active/0049-desktop-merge-views/user-story.md (FEATURE; AC check-offs only) |
| M | desktop/renderer/app.tsx (ROOT) |
| M | jest.config.cjs (JEST_CONFIG; MD20 applies) |
| M | tests/desktop/renderer/app.test.tsx (ROOT_TEST) |

## Untracked additions outside FEATURE (`git status --porcelain --untracked-files=all`)

- Production (11): `desktop/renderer/merge/` CategoryMatchView.tsx, IndexedRowTable.tsx, MergeView.tsx, TaskStatusBar.tsx, TransactionMatchView.tsx, categoryMatchReducer.ts, errorMessages.ts, mergeApi.ts, rowFormat.ts, transactionMatchReducer.ts, useSidecarTask.ts.
- Tests (15): `tests/desktop/renderer/merge/`:
  - the 14 files of `## Execution Terms`: CategoryMatchView.test.tsx, IndexedRowTable.test.tsx, MergeView.test.tsx, TaskStatusBar.test.tsx, TransactionMatchView.test.tsx, categoryMatchReducer.test.ts, errorMessages.test.ts, fakeMergeApi.ts, mergeApi.test.tsx, mergeSourceScan.test.ts, rowFormat.test.ts, transactionMatchReducer.test.ts, useSidecarTask.test.tsx, and valueEqualRows.test.tsx
  - the test-split file TransactionMatchView.errors.test.tsx (deviation-test-split.2026-12-03T11-08.md)
- All other untracked paths are evidence artifacts under FEATURE/evidence/.
- No path under `.claude/agent-memory/` changed. The preparation move of `.dev/potential/2026-12-03-desktop-merge-views.md` is not part of this working-tree diff.
- ROOT-dependent tests (app.status-banner.test.tsx, mount.test.tsx, main.test.tsx) are unchanged, per their [P0-T1] dispositions.

## Protected paths

| Check | Output |
|---|---|
| `git diff --name-only BASE -- quicken_helper/gui_viewers/merge_tab.py quicken_helper/gui_viewers/convert_tab.py quicken_helper/gui_viewers/app.py quicken_helper/gui_viewers/scaling.py tests/gui_viewers/ .dev/potential/2026-12-03-merge-tab-value-based-transaction-lookup.md` | empty |
| `git status --porcelain` over the same paths | empty |
| `git diff --name-only BASE -- '*.py' contracts/ desktop/shared/ desktop/preload/ desktop/main/ package-lock.json` | empty |
| `git diff BASE -- package.json` | empty |

S-12 and U-9: the Tk paths and their tests are unchanged, and the Python suite passes (final-qc-pytest.2026-12-03T11-23.md).

## Suppression tokens

A Grep for `eslint-disable`, `@ts-ignore`, `@ts-nocheck`, and `@ts-expect-error` over `desktop/renderer/merge/**`, `tests/desktop/renderer/merge/**`, `desktop/renderer/app.tsx`, `tests/desktop/renderer/app.test.tsx`, and `jest.config.cjs` found 0 occurrences. The two occurrences in the first scan were removed, as recorded in evidence/other/final-qa-restart.2026-12-03T11-22.md.

## Logical line counts (new or modified files)

| File | Lines | File | Lines |
|---|---|---|---|
| desktop/renderer/merge/categoryMatchReducer.ts | 197 | tests/desktop/renderer/merge/categoryMatchReducer.test.ts | 225 |
| desktop/renderer/merge/CategoryMatchView.tsx | 330 | tests/desktop/renderer/merge/CategoryMatchView.test.tsx | 365 |
| desktop/renderer/merge/errorMessages.ts | 104 | tests/desktop/renderer/merge/errorMessages.test.ts | 153 |
| desktop/renderer/merge/IndexedRowTable.tsx | 85 | tests/desktop/renderer/merge/fakeMergeApi.ts | 468 |
| desktop/renderer/merge/mergeApi.ts | 149 | tests/desktop/renderer/merge/IndexedRowTable.test.tsx | 137 |
| desktop/renderer/merge/MergeView.tsx | 77 | tests/desktop/renderer/merge/mergeApi.test.tsx | 149 |
| desktop/renderer/merge/rowFormat.ts | 222 | tests/desktop/renderer/merge/mergeSourceScan.test.ts | 186 |
| desktop/renderer/merge/TaskStatusBar.tsx | 81 | tests/desktop/renderer/merge/MergeView.test.tsx | 103 |
| desktop/renderer/merge/transactionMatchReducer.ts | 294 | tests/desktop/renderer/merge/rowFormat.test.ts | 310 |
| desktop/renderer/merge/TransactionMatchView.tsx | 481 | tests/desktop/renderer/merge/TaskStatusBar.test.tsx | 107 |
| desktop/renderer/merge/useSidecarTask.ts | 175 | tests/desktop/renderer/merge/transactionMatchReducer.test.ts | 352 |
| desktop/renderer/app.tsx (modified) | 82 | tests/desktop/renderer/merge/TransactionMatchView.errors.test.tsx | 321 |
| jest.config.cjs (modified) | 140 | tests/desktop/renderer/merge/TransactionMatchView.test.tsx | 498 |
| tests/desktop/renderer/app.test.tsx (modified) | 54 | tests/desktop/renderer/merge/useSidecarTask.test.tsx | 326 |
| | | tests/desktop/renderer/merge/valueEqualRows.test.tsx | 111 |

Follow-ups: evidence/other/follow-ups.2026-12-03T11-24.md.
