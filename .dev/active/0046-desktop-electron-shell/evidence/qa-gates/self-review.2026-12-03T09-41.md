# Self-Review: Desktop Electron Shell (#46)

Timestamp: 2026-12-03T09-41
Command: walk of SCRATCH/templates/policy-audit.yyyy-MM-ddTHH-mm.md, SCRATCH/templates/code-review.yyyy-MM-ddTHH-mm.md, and SCRATCH/templates/feature-audit.yyyy-MM-ddTHH-mm.md against `git diff BASE` plus the working-tree changes (BASE `9168b6d15f647ae19904dc9e2b4b0d12f832f307`)
EXIT_CODE: 0
Output Summary: Every checklist item is PASS or N/A; no FAIL row. Language in scope: TypeScript (plus JSON configuration and one HTML file). Python, PowerShell, Bash, and C# sections are N/A because no file of those languages changed. Supporting evidence: `final-qc-typescript-static.2026-12-03T09-38.md`, `final-qc-jest.2026-12-03T09-38.md`, `coverage-per-file.2026-12-03T09-38.md`, `scope-check.2026-12-03T09-39.md`, `boundary-violation-check.2026-12-03T09-21.md`, `build-and-thresholds.2026-12-03T09-32.md`. The acceptance walk (feature-audit template) is in `evidence/other/ac-verification.2026-12-03T09-41.md`.

## Policy Audit Template

### Coverage summary

| Language | Files changed | Tests | Result | Baseline coverage | Post-change coverage | New code coverage |
|---|---|---|---|---|---|---|
| TypeScript | 22 production files new, 1 edited (`app.tsx`), 1 HTML edited, 1 build config new | 202 tests in 32 suites | PASS, 202 pass, 0 fail | 100% lines, 100% branches (4 files, Phase 0) | 100% lines, 100% branches (25 files) | 100% lines, 100% branches |
| JSON | `package.json`, `tsconfig.json`, `package-lock.json` | N/A | Prettier PASS; `npm ls` one copy of `@types/node` | N/A | N/A | N/A |
| Python, PowerShell, Bash | 0 | N/A | N/A | N/A | N/A | N/A |

### 1. General Unit Test Policy

| Item | Status | Evidence |
|---|---|---|
| 1.1 Independence | PASS | Fakes are created per test (`createLifecycleHarness`, `createIpcHarness`, `new FakeQuickenHelperApi()`); every one of the 32 test files resets mocks in `afterEach`; the entry tests load `index.ts` in `jest.isolateModulesAsync`; the suite passes under parallel Jest workers. |
| 1.1 Isolation | PASS | One mirrored test file per production module; lifecycle tests split by concern (handshake, health, restart, shutdown); each test asserts one behavior. |
| 1.1 Fast execution | PASS | Full suite: 202 tests in 2.077 s (`final-qc-jest`). |
| 1.1 Determinism | PASS | Time flows through the injected `Timers`/`Clock` ports (`FakeScheduler`) or `jest.useFakeTimers()`; no randomness; no network or file writes (`scope-check`). |
| 1.1 Readability and maintainability | PASS | Descriptive `it` titles that match the plan names (86 named titles verified present); AAA comments in every test file; shared fakes under `tests/desktop/support/`. |
| 1.2 Baseline coverage documented | PASS | `evidence/baseline/jest-coverage-baseline.2026-12-03T08-53.md`: 100% lines and branches. |
| 1.2 No coverage regression | PASS | `--compare phase0`: total and every Phase 0 file 100 -> 100 (`coverage-per-file`). |
| 1.2 New code coverage | PASS | All 22 per-file entries 100% lines and 100% branches (thresholds 85/75 from `CLAUDE.md`). |
| 1.2 Comprehensive coverage | PASS | Every exported function and class has tests; type-only `ports.ts` and `bridge-api.ts` have no executable code. |
| 1.2 Positive flows | PASS | For example `correlates out-of-order responses by id`, `returns the client outcome unchanged in ready`, `getStatus resolves the CHANNEL_GET_STATUS result`. |
| 1.2 Negative flows | PASS | For example `rejects a method outside the allowlist with -32601`, `rejects params null, an array, and a string with -32602 and accepts {}`, `invoke rejects a malformed reply`. |
| 1.2 Edge cases | PASS | NDJSON split chunks, CRLF, empty and oversize lines; timeouts at the boundary (`times out at timeoutMs and not before`); blank `QUICKEN_HELPER_PYTHON`. |
| 1.2 Error handling | PASS | `handlers resolve and never reject`, `returns -32603 dialog_failed when the dialog port rejects`, `records a failed getStatus as unavailable`, non-Error throw tests. |
| 1.2 Concurrency | PASS | Out-of-order responses, a timeout racing a response (`ignores a timeout that fires after the response settled the request`), re-entrant `stop()` from status listeners. |
| 1.2 State transitions | PASS | Lifecycle tests cover every transition-table row; `projects every state to the SidecarStatus shape`; banner tests for every state. |
| 1.3 Clear failure messages | PASS | `toEqual` on whole outcome objects and status sequences shows the full difference on failure. |
| 1.3 Arrange-Act-Assert | PASS | `// Arrange`, `// Act`, `// Assert` sections in every test file (Grep: no test file without them). |
| 1.3 Document intent | PASS | Test titles state the behavior; helper functions carry doc comments. |
| 1.4 Avoid external dependencies | PASS | No network, process, display, or Electron launch; contract and CSP tests read committed files only. |
| 1.4 Use mocks and stubs | PASS | `jest.mock("electron")` and `jest.mock("node:child_process")` in the entry tests; `FakeChildProcess`, `FakeIpcMain`, `FakeIpcRenderer`, `FakeScheduler`, `FakeQuickenHelperApi`. |
| 1.4 Environment stability | PASS | No temporary files (Grep for `tmpdir`, `mkdtemp`, `writeFile`: none); `window.quickenHelper` set in tests is removed in `afterEach`. |
| 1.5 Pre-submission review | PASS | This document. |

### 2. General Code Change Policy

| Item | Status | Evidence |
|---|---|---|
| 2.1 Clarify the objective | PASS | Issue 46, `spec.md`, `user-story.md`. |
| 2.1 Read existing change plans | PASS | Plan `plan.2026-12-03T01-04.md`; upstream #45 and #47 presence recorded in `upstream-presence.2026-12-03T08-51.md`. |
| 2.1 Document the plan | PASS | Plan checked off on disk per task; task-check evidence per task. |
| 2.2 Simplicity first | PASS | Pure modules (framer, client, status projection, command resolution, window options) behind thin entries; no new framework. |
| 2.2 Reusability | PASS | Shared protocol and channel modules used by main, preload, and renderer; `errorOutcome` shared by client and handlers. |
| 2.2 Extensibility | PASS | Ports (`Timers`, `Logger`, `SpawnProcess`, `DialogPort`, `IpcMainLike`) allow alternate implementations; lifecycle configuration object with defaults. |
| 2.2 Separation of concerns | PASS | I/O confined to `index.ts`, `system-*` adapters, and `console-logger.ts`; dependency-cruiser layer rules pass. |
| 2.3 Cohesive modules | PASS | One concern per file (see the line-count table in `scope-check`). |
| 2.3 Under 500 lines | PASS | Largest production file 466 lines (`sidecar-lifecycle.ts`), largest test file 376 lines; none at 500. |
| 2.3 Public versus internal | PASS | Helpers such as `isInvokeOutcome`, `formatLine`, `settle` are module-private; exports are the documented API. |
| 2.3 No circular dependencies | PASS | dependency-cruiser `no-circular`: 0 violations. |
| 2.4 Descriptive names | PASS | kebab-case file names, PascalCase types, camelCase functions. |
| 2.4 Docs and docstrings | PASS | JSDoc on every exported function, class, and interface member that is not self-evident. |
| 2.4 Comment why | PASS | For example the re-entrancy comment in `launch()`, the copy-before-notify comment in the status store, the trust comment on `call`. |
| 2.5 Formatting | PASS | `npm run format:check` exit 0. |
| 2.5 Linting | PASS | `npm run lint` exit 0, 0 warnings. |
| 2.5 Type checking | PASS | `npm run typecheck` exit 0. |
| 2.5 Testing | PASS | Launcher `jest` full run with coverage exit 0, 202 passed. |
| 2.5 Full toolchain loop | PASS | Two final-QA passes; the first failed the Phase 0 compare and the loop restarted from formatting after remediation (`final-qc-jest`). |
| 2.5 Explicit reporting | PASS | Commands and exit codes recorded in each evidence file. |
| 2.6 Summarize changes | PASS | Task-check files, `scope-check`, and `pr-statements`. |
| 2.6 Design choices explained | PASS | Six deviation records under `evidence/other/`. |
| 2.6 Update supporting documents | N/A | No README or runbook covers the desktop shell yet; the spec and plan are the governing documents. |
| 2.6 Provide next steps | PASS | AC-17 (Python CI) and AC-18 (pull request body) are for the orchestrator. |

### 3. Language-Specific Code Change Policy

| Item | Status | Evidence |
|---|---|---|
| 3A Python (all rows) | N/A | No Python file changed (`git diff --name-only BASE -- quicken_helper pyproject.toml poetry.lock`: empty). |
| 3B PowerShell (all rows) | N/A | No PowerShell file changed. |
| 3C Bash (all rows) | N/A | No committed shell script changed. |
| 3D JSON formatting | PASS | `package.json` and `tsconfig.json` formatted by Prettier (`format:check` lists both). The repository JSON formatter targets governed configuration files, which these are not. |
| 3D Schema validation | N/A | `package.json` and `tsconfig.json` are not governed schema files. |
| 3D Required `$schema` | N/A | Not applicable to an npm manifest or `tsconfig.json`. |
| 3D Strict JSON only | PASS | Both files parse with `JSON.parse` (loaded by the edit script and by `package-desktop-entry.contract.test.ts`). |
| 3D Deterministic key order | N/A | The npm manifest keeps conventional field order; `main` was inserted after `description`. |
| TypeScript: strong typing, no `any` | PASS | No `any`; `unknown` narrowed by type guards; no unsafe assertion in production code. |
| TypeScript: ES modules, no `require` | PASS | Grep of `desktop/` for `require(` and `module.exports`: none. |
| TypeScript: discriminated unions for state | PASS | `LifecycleState` (`kind`) and `SidecarStatus` (`state`). |
| TypeScript: suppressions | PASS | Six single-line, single-rule suppressions in tests only, each with `-- <reason>`; none in production. |
| TypeScript: determinism allowlist | PASS | Banned APIs only in `system-timers.ts` and `system-clock.ts` (ESLint allowlist and Grep). |
| TypeScript: architecture boundaries | PASS | `npm run lint:arch` 0 violations; deliberate-violation check recorded. |
| TypeScript: no new runtime dependency | PASS | `electron`, `ajv`, `@types/node` are development dependencies. |

### 4. Language-Specific Unit Test Policy

| Item | Status | Evidence |
|---|---|---|
| 4A Python (all rows) | N/A | No Python test changed. |
| 4B PowerShell (all rows) | N/A | No Pester test changed. |
| TypeScript: Jest only, `*.test.ts(x)` | PASS | All 32 test files run under Jest through the launcher. |
| TypeScript: mirrored location | PASS | `tests/desktop/<layer>/...` mirrors `desktop/<layer>/...`; split files keep the module prefix (`ipc-handlers.dialogs.test.ts`, `sidecar-lifecycle.*.test.ts`, `app.status-banner.test.tsx`). |
| TypeScript: `afterEach` mock reset | PASS | `jest.resetAllMocks()` in all 32 test files. |
| TypeScript: renderer tests in jsdom | PASS | `@jest-environment jsdom` docblock in every renderer test. |
| TypeScript: coverage thresholds | PASS | 22 per-file entries plus the glob, enforced in the full run. |

### 5-10. Detail, metrics, gaps, verdict

| Item | Status | Evidence |
|---|---|---|
| 5 Test coverage detail | PASS | Per-file figures in `coverage-per-file.2026-12-03T09-38.md`. |
| 6 Test execution metrics | PASS | 32 suites, 202 tests, 2.077 s. |
| 7 Code quality checks | PASS | Static artifact: 0 findings in each step. |
| 8 Gaps and exceptions | PASS | No skipped or removed test; deviations recorded (Ajv strict options, ports clock re-export, lifecycle split, preload shape checks, per-file threshold values); type-only coverage exceptions named. |
| 9 Summary of changes | PASS | `scope-check` lists every changed file. |
| 10 Compliance verdict | PASS | Fully compliant for the TypeScript scope. |

## Code Review Template

### Findings table

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | Resolved (was a correctness defect) | `stop()` called from a status listener during `starting` returned with state `stopped`, but `launch()` continued to spawn and moved to `handshaking`. | Fixed in `desktop/main/sidecar-lifecycle.ts` (`launch()` returns when the state is no longer `starting`); covered by `stop() from a status listener during starting does not spawn`. |
| 2 | Info | `QuickenHelperClient.call` types results by `MethodMap` without re-validating them in the renderer. | Intentional: results come unchanged from the sidecar, whose results are pinned to the v1 schemas by the contract tests; documented on the method. |

No open Blocking, Major, or Minor finding.

### Implementation audit (TypeScript)

| Item | Status | Evidence |
|---|---|---|
| What changed well | PASS | Lifecycle state machine with a single client across restarts and a generation guard on child events; handlers that never reject. |
| Type safety and maintainability | PASS | Strict TypeScript with `exactOptionalPropertyTypes` and `noUncheckedIndexedAccess`; runtime guards at the preload trust boundary. |
| Error handling and logging | PASS | Specific `-326xx`/`-320xx` outcomes with `data.reason`; structured log details; `unavailable` banner state instead of a discarded error. |
| Python, PowerShell, C# audits | N/A | No such files changed. |

### Test quality audit

| Item | Status | Evidence |
|---|---|---|
| Determinism | PASS | Injected fake scheduler or Jest fake timers; no wall-clock reads in tests. |
| Isolation | PASS | One behavior per test; fakes per test. |
| Speed | PASS | 2.077 s for the full suite. |
| Diagnostics | PASS | Whole-object `toEqual` assertions and named state sequences. |

### Security and correctness checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | PASS | No credentials, tokens, or keys in the diff; no personal names or host paths (Grep in `scope-check`). |
| No unsafe subprocess or command construction | PASS | `spawn(command, args, { shell: false, windowsHide: true })`; arguments are a fixed array; the interpreter path comes from the environment override or a fixed `.venv` path. |
| Input validation at boundaries | PASS | IPC handlers check sender, method allowlist, params shape, and state; the preload checks reply and payload shapes; dialog options are filtered field by field. |
| Error handling remains explicit | PASS | No empty catch; every catch returns a typed outcome or logs with details. |
| Configuration and path handling is safe | PASS | Window: `contextIsolation`, `sandbox`, `webSecurity` on, `nodeIntegration` off; CSP meta tag; navigation and window-open denied; `node:path` per platform. |

### Research log

No external research was required; Electron, Vite 8, and Ajv behavior was confirmed against the installed packages and the build output.

### Verdict

Ready for the normal pull request flow after the orchestrator records AC-17 (Python CI jobs) and AC-18 (pull request body).

## Feature Audit Template

| Item | Status | Evidence |
|---|---|---|
| Scope and baseline recorded | PASS | BASE, branch, and evidence sources in `ac-verification`. |
| AC inventory transcribed from source files | PASS | `spec.md` `## Acceptance Criteria` (AC-1 to AC-18), `user-story.md` (US-1 to US-9), `issue.md` (IS-1 to IS-5). |
| Each criterion evaluated with evidence | PASS | One row per AC-1 to AC-16, US-1 to US-9, IS-1 to IS-5, and Design Decisions rows 1 to 18 in `ac-verification`. |
| Check-off per acceptance-criteria tracking | PASS | PASS items checked in `spec.md` and `user-story.md`; AC-17 and AC-18 left unchecked for the orchestrator. |
| Overall readiness | PASS | No FAIL, PARTIAL, or UNVERIFIED item within the executor scope. |
