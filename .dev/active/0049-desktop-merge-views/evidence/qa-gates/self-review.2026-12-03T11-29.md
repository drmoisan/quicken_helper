# Self-Review (Issue #49)

Timestamp: 2026-12-03T11-29
Command: walk of the staged templates SCRATCH/templates/policy-audit.yyyy-MM-ddTHH-mm.md, SCRATCH/templates/code-review.yyyy-MM-ddTHH-mm.md, and SCRATCH/templates/feature-audit.yyyy-MM-ddTHH-mm.md, against the diff from BASE (5dc649b) plus the untracked files listed in scope-check.2026-12-03T11-28.md
EXIT_CODE: 0
Output Summary: No FAIL row. The first walk found one FAIL: the duplicated action helpers in the two views (Reusability). It was fixed by `createActionRunner`, and the final QA loop re-ran from [P3-T1] (evidence/other/final-qa-restart.2026-12-03T11-26.md). This record is the walk over the fixed tree. The rows that apply to Python, PowerShell, Bash, JSON, and C# are N/A, because this feature changes no file in those languages.

Evidence used:
- final-qc-typescript-static.2026-12-03T11-27.md
- final-qc-python-static.2026-12-03T11-27.md
- final-qc-jest.2026-12-03T11-27.md
- coverage-per-file.2026-12-03T11-27.md
- final-qc-pytest.2026-12-03T11-27.md
- scope-check.2026-12-03T11-28.md
- baseline/jest-coverage-baseline.2026-12-03T10-40.md
- baseline/pytest-coverage-baseline.2026-12-03T10-42.md

## Policy audit template

| # | Checklist item | Result | Evidence |
|---|---|---|---|
| PA-1 | Coverage metrics by language (baseline, post-change, new code) | PASS | TypeScript baseline 100% line and branch (jest-coverage-baseline), post-change 100% and 100%; the 11 new files have no pre-change run and are each at 100%. Python baseline 96.04% and 93.5%, post-change 96.04% and 93.5%. |
| PA-2 | Coverage evidence checklist (baseline and post-change artifacts) | PASS | Baseline: jest-coverage-baseline.2026-12-03T10-40.md and pytest-coverage-baseline.2026-12-03T10-42.md. Post-change: final-qc-jest.2026-12-03T11-27.md, coverage-per-file.2026-12-03T11-27.md, and final-qc-pytest.2026-12-03T11-27.md. |
| PA-3 | Temporary artifacts cleanup | PASS | The helper scripts live only under SCRATCH (outside the repository). The repository holds no scratch script. `artifacts/python/issue49-junit.xml` is under the untracked `artifacts/` tree. |
| PA-4 | Independence | PASS | Every test builds its own fake (`createFakeMergeApi`). `afterEach` runs `cleanup()`, `jest.useRealTimers()`, and `jest.resetAllMocks()`. Jest ran the suites in parallel workers with 0 failures. |
| PA-5 | Isolation | PASS | One behavior per test. The reducers, `rowFormat`, `errorMessages`, the hook, the runner, and the components each have mirrored tests. |
| PA-6 | Fast execution | PASS | The full Jest run took 2.884 s for 363 tests. |
| PA-7 | Determinism | PASS | Fake timers are on in the component and hook tests. No `Date.now`, `setTimeout`, or `Math.random` appears in the merge code or tests (Grep, 0 matches). The fake emits notifications synchronously. |
| PA-8 | Readability and maintainability | PASS | Test names follow the plan's test names. Every test has Arrange, Act, and Assert sections. Shared builders live in `fakeMergeApi.ts`. |
| PA-9 | Baseline coverage documented | PASS | Phase 0 artifacts named in PA-2. |
| PA-10 | No coverage regression | PASS | `--compare phase0` (Jest, 26 entries) and the pytest compare (93 entries) printed no FAIL. |
| PA-11 | Changed files meet thresholds (85% line, 75% branch, CLAUDE.md) | PASS | `--files` prints PASS for all 12 files at 100% and 100%. |
| PA-12 | New code coverage at or above 90% | PASS | The 11 new files are each at 100% line and branch. |
| PA-13 | Comprehensive coverage | PASS | Every exported function and component is exercised; per-file 100%. |
| PA-14 | Positive flows | PASS | Load, auto-match, pair, unpair, why, save, category run, pair, unpair, save, and tab switching. |
| PA-15 | Negative flows | PASS | Cancelled open and save dialogs; actions disabled before load, while running, and while the status is not ready. |
| PA-16 | Edge cases | PASS | Value-equal rows (valueEqualRows); dangling pairs skipped (`renders qif, excel, and pair lists by index`, `derives unmatched rows from pairs`); empty tables; null `stats`; null `transactions_written`; stale selection indices. |
| PA-17 | Error handling | PASS | Every D4 code through a view (TransactionMatchView.errors.test.tsx, CategoryMatchView.test.tsx). `describeError` table tests. Invoke rejection is mapped to -32603 (mergeApi.test.tsx). |
| PA-18 | Concurrency | PASS | Notification buffering before the `task_id` response, other-task notifications ignored, and one task at a time (useSidecarTask.test.tsx). |
| PA-19 | State transitions | PASS | Reducer tests cover each action and each D4 state effect. |
| PA-20 | Clear failure messages | PASS | `toEqual` on exact params and texts. `rowAt` throws with the missing position. |
| PA-21 | Arrange-Act-Assert pattern | PASS | All new tests use the three commented sections. |
| PA-22 | Document intent | PASS | Descriptive test names; doc comments on helpers. |
| PA-23 | Avoid external dependencies | PASS | No network, process, or temporary file. `mergeSourceScan.test.ts` only reads committed sources through literal paths. |
| PA-24 | Use mocks and stubs | PASS | `FakeMergeApi` for the port; `FakeQuickenHelperApi` (existing) for the ROOT test; a stub `SidecarTask` for the runner tests. |
| PA-25 | Environment stability | PASS | No global state except `window.quickenHelper`, which app.test.tsx deletes in `afterEach`. No temporary files. |
| PA-26 | Pre-submission review | PASS | This record. |
| PA-27 | Clarify the objective | PASS | Issue #49, spec.md, user-story.md. |
| PA-28 | Read existing change plans | PASS | plan.2026-12-03T01-04.md, executed in order. |
| PA-29 | Document the plan | PASS | The plan, with tasks checked off and task-check evidence for each. |
| PA-30 | Simplicity first | PASS | `useReducer` plus pure reducers (MD1); no state library or router (MD11). |
| PA-31 | Reusability | PASS | The shared `createActionRunner` (after the fix), `IndexedRowTable`, `TaskStatusBar`, `rowFormat`, `errorMessages`, and the reused banner status store. |
| PA-32 | Extensibility | PASS | The `MergeApi` port interface lets a fake or a real bridge be injected through `MergeApiProvider`. |
| PA-33 | Separation of concerns | PASS | Pure reducers and formatters; I/O only through the port; no `window` in the merge code (mergeSourceScan). |
| PA-34 | Cohesive modules | PASS | One concern per file, as in spec `## Proposed File Inventory`. |
| PA-35 | At or below the 800-line hard limit | PASS | Largest new file 498 lines; no file at or above 700 (scope-check). |
| PA-36 | Public vs internal | PASS | Helpers such as `deriveCategoryRows`, `unmatchedRows`, `applyList`, and `applyError` are module-private. |
| PA-37 | No circular dependencies | PASS | dependency-cruiser 0 violations, 45 modules. |
| PA-38 | Descriptive names | PASS | Inspected. File names follow the spec and plan inventory (Info: `.claude/rules/typescript.md` prefers kebab-case file names; the plan fixed these names). |
| PA-39 | Docs and docstrings | PASS | JSDoc on every exported function, interface, and component. |
| PA-40 | Comment why, not what | PASS | Comments cite spec decisions (MD7, MD9, MD15, MD16, MD19) and the reasons for each fallback branch. |
| PA-41 | Formatting | PASS | `npm run format:check` exit 0. |
| PA-42 | Linting | PASS | ESLint exit 0, 0 warnings. |
| PA-43 | Type checking | PASS | `tsc --noEmit` exit 0. |
| PA-44 | Testing | PASS | Jest 363 of 363 passed; pytest 1465 of 1465 passed. |
| PA-45 | Full toolchain loop | PASS | One clean pass after two restarts (final-qa-restart records). |
| PA-46 | Explicit reporting | PASS | Commands and results are in the qa-gates artifacts. |
| PA-47 | Summarize changes | PASS | Executor completion report. |
| PA-48 | Design choices explained | PASS | Deviation records: upstream reconciliation, test split, and the final-QA restarts. |
| PA-49 | Update supporting documents | PASS | Only the spec and user-story AC check-offs; spec content not edited, as instructed. |
| PA-50 | Provide next steps | PASS | follow-ups.2026-12-03T11-24.md; the CI items are pending. |
| PA-51 | Python, PowerShell, Bash, and JSON sections (3A to 3D, 4A, 4B) | N/A | No file in those languages changed. The Python static stages and pytest ran as regression gates and passed. |
| PA-52 | CI cross-check | PASS | CI has not run (no commit). The checks to compare at the reviewed head are `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`, all claimed `pass` from the local final QC. The orchestrator compares them after commit. |
| PA-53 | Gaps, exceptions, removed tests | PASS | No gaps. No exceptions. No planned test removed. Supplementary tests were added (deviation records). |

## Code review template

| # | Checklist item | Result | Evidence |
|---|---|---|---|
| CR-1 | Findings table: no Blocker or Major | PASS | Remaining findings: Info, file names are PascalCase or camelCase as fixed by the plan, not kebab-case; Info, follow-up FU-2 (in-flight task on a sidecar restart). The reusability finding was fixed before this walk. |
| CR-2 | TypeScript: type safety | PASS | No `any`, no `as` assertion, no suppression (Grep, 0 matches). The `exactOptionalPropertyTypes` and `noUncheckedIndexedAccess` settings are honored. |
| CR-3 | TypeScript: maintainability | PASS | Every new file is below 500 lines; the shared helpers are factored out. |
| CR-4 | TypeScript: error handling | PASS | `callMethod` maps a rejected invoke to -32603. Every D4 code maps to an inline alert. Nothing is swallowed silently; -32005 during cancel is ignored by spec. |
| CR-5 | Python, PowerShell, and C# implementation audits | N/A | Not in scope. |
| CR-6 | Test quality: determinism, isolation, speed, diagnostics | PASS | See PA-4 to PA-8 and PA-20. |
| CR-7 | No secrets in code | PASS | Inspected; only fixture paths such as `data/bank.qif`. |
| CR-8 | No unsafe subprocess or command construction | PASS | None; the renderer has no process access (mergeSourceScan, dependency-cruiser). |
| CR-9 | Input validation at boundaries | PASS | Paths come only from the native dialogs (read-only fields, MD9). Results are typed by the v1 schema pinned by the contract tests. |
| CR-10 | Error handling remains explicit | PASS | See CR-4. |
| CR-11 | Configuration and path handling is safe | PASS | `defaultOutputPath` and `defaultNormalizedPath` only replace the extension. `jest.config.cjs` only adds per-file thresholds. |
| CR-12 | Research log | PASS | No external research was required; the upstream contracts were read from the repository ([P0-T1]). |

## Feature audit template

| # | Checklist item | Result | Evidence |
|---|---|---|---|
| FA-1 | Scope and baseline recorded | PASS | BASE 5dc649b, head = the working tree on `feature/desktop-merge-views-49`; requirements sources spec.md and user-story.md. |
| FA-2 | AC inventory from the source files | PASS | S-1 to S-13 (spec.md `## Acceptance Criteria`) and U-1 to U-9 (user-story.md). |
| FA-3 | AC evaluation with evidence | PASS | evidence/other/ac-verification.2026-12-03T11-29.md: 22 rows, all PASS. |
| FA-4 | Parity: every spec `## Parity Table` row checked against research `## Tk Merge Inventory` (S-9, U-7) | PASS | Every inventory row maps to a parity row; see the parity walk below. |
| FA-5 | AC check-off consistent with evaluation | PASS | 13 of 13 S items and 9 of 9 U items are checked. The spec `## Definition of Done` items are not S-n or U-n items, so they are left for the orchestrator; the CI item there is pending-CI. |

### Parity walk (FA-4)

| Research inventory row | Parity table row | Implementation check |
|---|---|---|
| Input QIF entry + Browse, `<stem>_updated.qif` default | Input QIF entry + Browse; Default output | `browse input sets the path and default output` |
| Excel entry + Browse | Excel entry + Browse | `browse excel and output use their dialogs and filters` |
| Output QIF entry + Browse | Output QIF entry + Browse | same test |
| Paths are free-text entries | Free-text path entry (removed, MD9) | `path fields are read-only` |
| Output Only Matched Items | checkbox → `only_matched` | `save sends the dialog path (only matched true/false)` |
| Preview Window and preview panes | Preview checkbox, one details panel | `preview shows the selected row details` |
| Load button; Load behavior (validation, stats, warnings, failure clears) | Load button; path validation; info text; failure clears | the load tests; `input parse error resets load state` |
| Auto-Match; "No session loaded"; counts | Auto-Match; message; counts | `auto-match sends run then list and shows counts`; `invalid state shows the load text` |
| Normalize Categories button; category pop-out entry ("Load data first.") | Categories tab; tab disabled and -32002 text | MergeView tests; `invalid state shows Run transaction matching first.` |
| Three listboxes and their labels | Three tables with columns (MD13) | `tables show the Tk column headers` |
| List refresh and ordering; position recovery defect | List ordering (index tiebreak); position recovery removed (MD4) | `lists derive unmatched rows and sort in Tk order`; valueEqualRows |
| Export… per list; Export list behavior | Per-list Export (omitted, MD14) | follow-up FU-1 |
| Match Selected; manual pair | Match Selected → Pair | `pair sends stored indices and refreshes` |
| Unmatch Selected; manual unpair precedence | Unmatch Selected (selected pair only, MD16) | `unpair sends the selected pair and refreshes` |
| Why not matched?; match reason | Why not matched? | `why not matched shows the reason` |
| Apply Updates & Save; Save (confirm overwrite, Done dialog) | Apply & Save; Confirm Overwrite replaced | `save sends the dialog path` (`overwrite: true`) |
| Info text area | Info text area → status region | the status-line assertions |
| Error reporting (modal) | Error dialogs → `role="alert"` (MD10) | `alert region shows severity and text`; the D4 tests |
| Unbound `_m_normalize_payees` | not carried over | nothing to implement |
| Category sets (`compute_category_sets`) | `match.categories.run` sources | `run sends categories run then list and shows the summary line` |
| Category count dialog | Category summary line | same test |
| `CategoryMatchSession` (no Tk consumer) | additions: run, lists, pair, unpair, save | the CategoryMatchView tests |
| (none) progress | addition: TaskStatusBar | TaskStatusBar and progress tests |

Result: every row of the research inventory maps to a parity table row, and each mapped behavior has a passing test or a recorded follow-up.
