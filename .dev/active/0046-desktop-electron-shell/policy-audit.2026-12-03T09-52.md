# Policy Compliance Audit: Desktop Electron Shell (Issue #46)

---

**Audit Date:** 2026-12-03  
**Code Under Test:** merge base `9168b6d15f647ae19904dc9e2b4b0d12f832f307` of the base branch `origin/epic/gui-modernization-integration` and reviewed head `011ae8e45984f7a13e32b5025f4437bc899614fa` (branch `feature/desktop-electron-shell-46`; no pull request exists yet and the branch is not on the remote); the diff between them lists 108 changed files  
**Review Type:** First review

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| TypeScript (`.ts`) | 52 TypeScript files: 23 production files added (21 with executable code, 2 type-only: `desktop/main/ports.ts`, `desktop/shared/ipc/bridge-api.ts`), 1 production file modified (`desktop/renderer/app.tsx`), 26 test files and 7 test-support files added, `vite.desktop.config.ts` added (build configuration) | 202 tests in 32 suites | ✅ 202 pass, 0 fail | 100% lines (31/31), 100% branches (4/4) over 4 files (`Phase 0 baseline`) | 100% lines (617/617), 100% branches (299/299) over 25 files; every production file 100% / 100% PASS | 100% lines (599/599 lines of the 21 new executable files and the modified `app.tsx` covered; 295/295 branches) |
| JavaScript configuration (`.cjs`, `.mjs`) | 3 files modified (`jest.config.cjs`, `.dependency-cruiser.cjs`, `eslint.config.mjs`) | N/A | ✅ lint and format clean | N/A (tool configuration, outside `collectCoverageFrom`) | N/A | N/A |
| Python (`.py`) | 0 files (no `.py`, `pyproject.toml`, or `poetry.lock` change) | 1465 tests | ✅ 1465 pass, 0 fail | N/A - no Python production line changed | N/A - regression run only | N/A - no Python production line changed |
| JSON / HTML | `package.json`, `package-lock.json`, `tsconfig.json`, `desktop/renderer/index.html` | N/A | ✅ Prettier clean; `npm ls @types/node` one version | N/A | N/A | N/A |
| Markdown (feature folder, agent memory) | 46 files | N/A | N/A (documentation and evidence) | N/A | N/A | N/A |

### Coverage Evidence Checklist

- TypeScript baseline coverage artifact: `.dev/active/0046-desktop-electron-shell/evidence/baseline/jest-coverage-baseline.2026-12-03T08-53.md` (full Jest run, 8 tests, totals 100% / 100% over `clock.ts`, `app.tsx`, `main.tsx`, `mount.tsx`)
- TypeScript post-change coverage artifact: `.dev/active/0046-desktop-electron-shell/evidence/qa-gates/final-qc-jest.2026-12-03T09-38.md` and `coverage-per-file.2026-12-03T09-38.md`; reviewer read of `artifacts/typescript/coverage/coverage-summary.json` of that full run (totals 617/617 lines, 299/299 branches, 25 files)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Python baseline coverage artifact: N/A - no Python file changed; the regression run is `.dev/active/0046-desktop-electron-shell/evidence/qa-gates/final-qc-python.2026-12-03T09-46.md`
- Python post-change coverage artifact: N/A - no Python file changed; CI `Enforce Python coverage thresholds` is pending the pull request (AC-17)
- Per-language comparison summary: section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

Assumption: the agent definition names `coverage/lcov.info` as the TypeScript coverage artifact. This repository configures Jest to write `artifacts/typescript/coverage/` (`jest.config.cjs` `coverageDirectory`). The reviewer reads `coverage-summary.json` of the full final run. The `lcov.info` file in the same folder lists only `json-rpc-client.ts` and `sidecar-lifecycle.ts`; it was written by an earlier selection run (the final run used the `json-summary` and `text` reporters only) and is not read as a repository-wide figure.

**CI-proven checks:** No CI run exists for this head, because no pull request has been opened. Format, lint, type-check, boundary, test, and build results are read from the final-QA artifacts and are not re-run during the review. Each check the review relies on is recorded in `## CI Cross-check` with its local source.

---

## Executive Summary

The branch adds the Electron desktop shell of epic #44 (decisions D2, D6, D7, D8, D10): an Electron main process under `desktop/main/` (sidecar lifecycle state machine, NDJSON framer, JSON-RPC client, IPC handlers with sender, allowlist, params, and state checks, notification forwarder, dialog adapter, window options and CSP, Python command resolution, timer and clock adapters, thin entry), a sandboxed preload bridge (`create-bridge.ts`, thin `index.ts`), shared protocol and IPC types, a renderer API client, status store, and status banner, `ajv` draft 2020-12 contract tests against `contracts/sidecar-protocol/v1/`, a dependency-cruiser rule for Electron value imports, 22 explicit Jest per-file threshold entries, two ESLint determinism allowlist entries, a CSP meta tag, a Vite configuration for the main and preload bundles, and the development dependencies `electron`, `ajv`, and `@types/node` (`git diff --stat 9168b6d..HEAD`, reviewer run). No `.py` file, no Tk module, no workflow, and no harness-managed file is changed.

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` is absent on the head; tier classification not applicable)
- ✅ `.claude/rules/architecture-boundaries.md` (through `.claude/rules/typescript.md` `## Architecture Boundaries`)
- ✅ `.claude/rules/tonality.md`

**Language-specific policies evaluated:**
- ✅ `.claude/rules/typescript.md` + `.claude/rules/typescript-suppressions.md`
- N/A `.claude/rules/python.md` + `.claude/rules/python-suppressions.md` (no `.py` file changed; regression run only)
- N/A `.claude/rules/powershell.md` (no PowerShell file in the branch diff)
- N/A Bash (no `.sh` or `.bats` file in the branch diff)

Toolchain results: the restarted final QA pass records `format:check`, `lint` (0 errors, 0 warnings), `typecheck` (0 errors), and `lint:arch` (0 violations, 34 modules, 72 dependencies) at exit 0 in one pass; Jest 202 passed in 32 suites with every production file at 100% line and branch and the Phase 0 comparison unchanged; Black 194 unchanged, Ruff clean, Pyright 0 errors, pytest 1465 passed. `npm run build:desktop` produced `dist/desktop/main.cjs` and `dist/desktop/preload.cjs` (`build-and-thresholds.2026-12-03T09-32.md`).

One blocking finding is recorded in `code-review.2026-12-03T09-52.md` (finding 1): the renderer that the new entry loads with `loadFile` references its script at the root-absolute path `/assets/index-<hash>.js`, so under `file://` the script does not resolve to `dist/renderer/assets/` and the `npm run desktop:start` entry shows no renderer content. The policy sections below are otherwise compliant.

**Temporary artifacts cleanup:**
- ✅ No temporary or one-time script was added to the repository; the coverage-compare, Ajv probe, and edit helpers lived in the session scratch directory (`SCRATCH/issue-46-*`).
- ✅ The deliberate-violation probe `desktop/main/boundary-probe.ts` was deleted (`boundary-violation-check.2026-12-03T09-21.md`; not in the diff or the working tree).
- Scripts created during development: scratch-only.

---

## Rejected Scope Narrowing

None. The delegation names the base branch, merge base, head, feature folder, AC sources, evidence, and epic constraints, and asks for the full review. The instruction to read the final-QC static artifacts rather than re-run format, lint, and type checks matches the evidence model of the agent definition and does not narrow scope. The instruction to classify AC-17 and AC-18 as awaiting the PR and CI stage concerns the classification of orchestrator-owned criteria, not the audit scope. The audit covers the full branch diff against `origin/epic/gui-modernization-integration` (108 paths).

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | Fakes are created per test (`createLifecycleHarness`, `createIpcHarness`, `FakeQuickenHelperApi`, `createFakes()` in `index.test.ts`); every test file calls `jest.resetAllMocks()` in `afterEach`; the entry tests import `index.ts` inside `jest.isolateModulesAsync`; the suite passes under parallel Jest workers. |
| **Isolation** - Each test targets single behavior | ✅ PASS | One mirrored test file per production module; lifecycle tests split by concern (`handshake`, `health`, `restart`, `shutdown`); test titles name one behavior each (for example `rejects a method outside the allowlist with -32601`, `first ok ping resets the counter`). |
| **Fast Execution** - Tests complete quickly | ✅ PASS | Full Jest run 202 tests in 2.077 s (`final-qc-jest.2026-12-03T09-38.md`). |
| **Determinism** - Consistent results | ✅ PASS | Time flows through the injected `Timers` and `Clock` ports driven by the manual `FakeScheduler`; `jest.useFakeTimers()` is used in `system-timers.test.ts`, `system-clock.test.ts`, and `index.test.ts` (the last one so that the real `systemTimers` adapter wired by the entry never schedules a real timer; Minor documentation finding 2 in the code review). Reviewer scan of the added lines under `desktop` and `tests/desktop`: `setTimeout` and `Date.now` appear only in `system-timers.ts` and `system-clock.ts`; no `Math.random`, `tmpdir`, `mkdtemp`, or `writeFile`. No test spawns a real process or launches Electron (`electron` and `node:child_process` are mocked in the entry tests). |
| **Readability & Maintainability** - Clear structure | ✅ PASS | `describe` per unit, sentence-form `it` names that match the plan names, `// Arrange`, `// Act`, `// Assert` sections, documented helpers under `tests/desktop/support/`. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** TypeScript 100% lines (31/31), 100% branches (4/4) over four files<br>**Command:** `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage --coverageReporters=json-summary --coverageReporters=text`<br>**Artifact:** `evidence/baseline/jest-coverage-baseline.2026-12-03T08-53.md`<br>**Timestamp:** 2026-12-03 08:53 |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** TypeScript 100% lines (617/617), 100% branches (299/299)<br>**Change:** +0.00% lines, +0.00% branches<br>**Status:** `--compare phase0` reports no drop for the total or any Phase 0 file (`coverage-per-file.2026-12-03T09-38.md`). |
| **Changed Files Meet Thresholds** | ✅ PASS | **Post-change coverage:** each of the 22 per-file entries 100% lines and 100% branches; modified `app.tsx` 13/13 lines, 8/8 branches (reviewer read of `coverage-summary.json`)<br>**Thresholds:** 85% line, 75% branch (root `CLAUDE.md` `## Coverage Thresholds`, governing under the threshold precedence)<br>**Status:** every new and modified production file meets both thresholds. |
| **New Code Coverage ≥90%** | ✅ PASS | 100% lines (599/599 lines of the new and modified production files covered; 295/295 branches). |
| **Comprehensive Coverage** | ✅ PASS | Every exported function and class has direct tests; the two type-only modules have no executable code and are not omitted by configuration (they are in `collectCoverageFrom` and report no statements). |
| **Positive Flows** - Valid inputs | ✅ PASS | `correlates out-of-order responses by id`, `returns the client outcome unchanged in ready`, `validates every example message`, `uses the .venv interpreter on win32`. |
| **Negative Flows** - Invalid inputs | ✅ PASS | `rejects a method outside the allowlist with -32601`, `rejects params null, an array, and a string with -32602 and accepts {}`, `isTrustedSender rejects another frame URL`, `invoke rejects a malformed reply`. |
| **Edge Cases** - Boundary conditions | ✅ PASS | NDJSON split chunks, CRLF, empty and oversize lines; timeout boundary tests; blank `QUICKEN_HELPER_PYTHON`. |
| **Error Handling** - Error paths | ✅ PASS | `handlers resolve and never reject`, `records a non-Error throw as text`, dialog port rejection mapped to -32603 `dialog_failed`. |
| **Concurrency** - If applicable | ✅ PASS | Out-of-order responses; a timeout racing a settled response; re-entrant `stop()` from status listeners during `starting` and `stopping`. |
| **State Transitions** - If applicable | ✅ PASS | Lifecycle tests cover the transition-table rows (start, handshake success, mismatch, timeout, ping miss, degraded recovery, restart limit, shutdown with and without kill); `projects every state to the SidecarStatus shape`. |

### 1.2.1 Per-Language Coverage Comparison

- TypeScript (`.ts`): Baseline: 100% lines / 100% branches (from the `Phase 0 baseline` artifact, 31/31 lines and 4/4 branches) -> Post-change: 100% lines / 100% branches (617/617 lines, 299/299 branches). Change: +0.00% lines / +0.00% branches. New/changed-code coverage: 100% lines (599/599 lines of the new and modified production files covered; 295/295 branches). New files: `desktop/main/console-logger.ts` 100% line and 100% branch; `dialog-adapter.ts` 100% / 100%; `index.ts` 100% / 100%; `ipc-handlers.ts` 100% / 100%; `json-rpc-client.ts` 100% / 100%; `lifecycle-status.ts` 100% / 100%; `ndjson-framer.ts` 100% / 100%; `notification-forwarder.ts` 100% / 100%; `python-command.ts` 100% / 100%; `sidecar-lifecycle.ts` 100% / 100% (176/176, 67/67); `system-clock.ts` 100%, no branches; `system-timers.ts` 100%, no branches; `window-options.ts` 100% / 100%; `desktop/preload/create-bridge.ts` 100% / 100%; `desktop/preload/index.ts` 100%, no branches; `desktop/renderer/api/quicken-helper-client.ts` 100% / 100%; `sidecar-status-store.ts` 100% / 100%; `desktop/renderer/components/sidecar-status-banner.tsx` 100% / 100%; `desktop/shared/ipc/channels.ts` 100% / 100%; `desktop/shared/protocol/json-rpc.ts` 100% / 100%; `v1-methods.ts` 100%, no branches; type-only `desktop/main/ports.ts` and `desktop/shared/ipc/bridge-api.ts` have no executable statements. Modified files: `desktop/renderer/app.tsx` 100% line and 100% branch (Phase 0 100% / 100%; no regression on changed lines). Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/qa-gates/final-qc-jest.2026-12-03T09-38.md`, `evidence/qa-gates/coverage-per-file.2026-12-03T09-38.md`, `artifacts/typescript/coverage/coverage-summary.json`.
- Python (`.py`): zero changed files on the branch; no coverage verdict required. Regression run: 1465 passed (`final-qc-python.2026-12-03T09-46.md`); the CI step `Enforce Python coverage thresholds` will run on the pull request (AC-17, orchestrator-owned).
- PowerShell, C#: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | `toEqual` on whole outcome objects and status sequences; role-based queries in the banner tests. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | `// Arrange`, `// Act`, `// Assert` sections in every test file. |
| **Document Intent** | ✅ PASS | Sentence-form titles; doc comments on helpers such as `loadEntry`, `createFakes`, `FakeScheduler`. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | No network, process spawn, display, or Electron launch; the contract, CSP, and package-entry tests read committed files with `node:fs` and write nothing. |
| **Use Mocks/Stubs** | ✅ PASS | `jest.mock("electron")` and `jest.mock("node:child_process")` only in the entry tests (spec decision 8); `FakeChildProcess`, `FakeIpcMain`, `FakeIpcRenderer`, `FakeScheduler`, `FakeQuickenHelperApi`. |
| **Environment Stability** | ✅ PASS | No temporary file; `window.quickenHelper` set in renderer tests is removed in `afterEach`; Windows paths built with `path.win32` and `path.posix` explicitly. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the required policy audit for the branch at the reviewed head. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | `issue.md` (Work Mode `full-feature`), `spec.md` (18 design decisions, 18 criteria), `user-story.md` (9 criteria), research `research/research.2026-12-03T06-10.md`, epic D2, D6, D7, D8, D10. |
| **Read existing change plans** | ✅ PASS | `plan.2026-12-03T01-04.md` (20 tasks, all checked); `upstream-presence.2026-12-03T08-51.md` records the #45 and #47 merges. |
| **Document the plan** | ✅ PASS | Task checks P1-T1 to P3-T2, phase gates P1 to P3, final-QA artifacts, scope check, self-review, five deviation records. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | Pure modules (framer, client, status projection, command resolution, window options) behind two thin entries; no new framework. |
| **Reusability** | ✅ PASS | Shared protocol and channel modules used by main, preload, and renderer; `errorOutcome` shared by client and handlers; `Clock` reused from `desktop/shared/clock.ts`. |
| **Extensibility** | ✅ PASS | Ports (`Timers`, `Logger`, `SpawnProcess`, `DialogPort`, `IpcMainLike`); `LifecycleConfig` with defaults and partial overrides. |
| **Separation of concerns** | ✅ PASS | I/O confined to `index.ts`, the `system-*` adapters, and `console-logger.ts`; Electron values imported only by the two entries, enforced by `electron-value-import-outside-entry`. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | One concern per file; layer folders follow epic D6. |
| **At or below the 800-line hard limit** | ✅ PASS | Logical line counts at the reviewed head (reviewer run, `len(content.splitlines())`): largest production file `desktop/main/sidecar-lifecycle.ts` 466; largest test file `tests/desktop/contracts/protocol-v1.contract.test.ts` 376. No covered file at or above 700 lines; `config/file-size-baseline.json` is not in the diff. |
| **Public vs internal** | ✅ PASS | Helpers such as `settle`, `runDialog`, `reasonOf`, `describeError` are module-private. |
| **No circular dependencies** | ✅ PASS | `lint:arch`: 0 violations including `no-circular`. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | Kebab-case files; `SidecarLifecycle`, `registerIpcHandlers`, `resolveSidecarCommand`, `buildContentSecurityPolicy`. |
| **Docs/docstrings** | ✅ PASS | TSDoc on exported functions, classes, and interface members. |
| **Comment why, not what** | ✅ PASS | Re-entrancy comment in `launch()`; sender-first order comment in `registerIpcHandlers`; decision references in the entries and Vite configuration. |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `npm run format:check`; `env -u VIRTUAL_ENV poetry run black --check .`<br>**Result:** Prettier clean; Black 194 unchanged (`final-qc-typescript-static.2026-12-03T09-38.md`, `final-qc-python.2026-12-03T09-46.md`) |
| **2. Linting** | ✅ PASS | **Command:** `npm run lint`; `poetry run ruff check --no-fix`<br>**Result:** ESLint 0 errors, 0 warnings; Ruff clean |
| **3. Type checking** | ✅ PASS | **Command:** `npm run typecheck`; `poetry run pyright`<br>**Result:** tsc 0 errors; Pyright 0 errors |
| **4. Architecture boundaries** | ✅ PASS | **Command:** `npm run lint:arch`<br>**Result:** 0 violations; deliberate value-import probe rejected by `electron-value-import-outside-entry` (`boundary-violation-check.2026-12-03T09-21.md`) |
| **5. Testing** | ✅ PASS | **Command:** launcher `jest --coverage`; launcher `pytest`<br>**Result:** Jest 202 passed; pytest 1465 passed |
| **Full toolchain loop** | ✅ PASS | The first final pass failed the Phase 0 total comparison (99.83 / 98.65); tests were added, a re-entrancy defect in `launch()` was fixed, and the loop restarted from formatting; the restart pass is clean. Contract stage: the ajv contract tests run inside Jest; integration lane: CI. |
| **Explicit reporting** | ✅ PASS | Commands and exit codes recorded under `evidence/baseline/`, `evidence/qa-gates/`, and `evidence/other/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit `011ae8e` message; `scope-check.2026-12-03T09-39.md`; `pr-statements.2026-12-03T09-39.md`. |
| **Design choices explained** | ✅ PASS | Spec decisions 1-18; deviation records for Ajv strict options, the ports clock re-export, the lifecycle split, preload shape checks, and per-file threshold values. |
| **Update supporting documents** | ✅ PASS | No README or runbook covers the desktop shell yet; the spec and plan govern. `CLAUDE.md` is not changed (the TypeScript toolchain section from #45 still applies). |
| **Provide next steps** | ✅ PASS | AC-17 and AC-18 are recorded for the orchestrator at PR creation and S9. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: TypeScript Code Change Policy Compliance

#### 3A.1 Tooling & Baseline

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Formatting with Prettier** | ✅ PASS | **Command:** `npm run format:check`<br>**Result:** exit 0 (now includes `vite.desktop.config.ts`) |
| **Linting with ESLint** | ✅ PASS | **Command:** `npm run lint`<br>**Result:** 0 problems |
| **Type checking with tsc** | ✅ PASS | **Command:** `npm run typecheck`<br>**Result:** 0 errors |
| **Testing with Jest** | ✅ PASS | **Command:** launcher `jest --coverage`<br>**Result:** 202 passed |

#### 3A.2 TypeScript Design & Typing

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Strong typing** | ✅ PASS | No `any` in production or tests (reviewer Grep for `: any` and `as any`: none); `unknown` narrowed by guards at the preload and IPC boundaries. |
| **Discriminated unions for state** | ✅ PASS | `LifecycleState` (`kind`), `SidecarStatus` (`state`), `InvokeOutcome` (`ok`), `RestartDecision` (`kind`). |
| **Determinism ban** | ✅ PASS | The ESLint allowlist names only `desktop/main/system-timers.ts` and `desktop/main/system-clock.ts`; reviewer Grep confirms the banned APIs appear only there. |
| **Suppressions** | ✅ PASS | Six `// eslint-disable-next-line <rule> -- <reason>` lines, all in tests (`security/detect-non-literal-fs-filename` four times for committed-file reads, `@typescript-eslint/only-throw-error` twice for non-Error throw tests); each matches the pre-authorized single-rule, single-line pattern with a specific reason. No `@ts-ignore`, `@ts-nocheck`, `@ts-expect-error`, or file-level disable. |
| **ES modules** | ✅ PASS | No `require(` or `module.exports` in `desktop/` or `tests/desktop/`; the built bundles are CommonJS by design (spec decision 4). |
| **Architecture boundaries** | ✅ PASS | New rule `electron-value-import-outside-entry` (`dependencyTypesNot: ["type-only"]`); `lint:arch` 0 violations; value-import probe rejected, type-only probe accepted. |
| **No new runtime dependency** | ✅ PASS | `electron`, `ajv`, and `@types/node` are development dependencies. |

#### 3A.3 TypeScript Error Handling

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Fail fast with clear errors** | ✅ PASS | `getQuickenHelperApi` throws when the bridge is absent; `writeLine` throws when no sidecar is running; the preload rejects malformed replies naming the channel. |
| **No catch-all without context** | ✅ PASS | `settle` and `runDialog` convert throws to -32603 outcomes with `reason` and `detail` (decision 1); the spawn catch records the failure and enters restart. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: TypeScript Unit Test Policy Compliance

#### 4A.1 Framework and Scope

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Jest** | ✅ PASS | Jest with `ts-jest`; renderer tests opt into `jsdom` by docblock. |
| **Coverage expectation** | ✅ PASS | Recorded glob key plus 22 explicit per-file entries reading `lineThreshold` and `branchThreshold` from `CLAUDE.md`; `collectCoverageFrom` excludes only `desktop/**/*.d.ts`; no production file excluded. |

#### 4A.2 Test Style and Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Focused unit tests** | ✅ PASS | One behavior per test. |
| **Mock reset** | ✅ PASS | `afterEach` calls `jest.resetAllMocks()` in every test file. |
| **Organization** | ✅ PASS | `tests/desktop/<layer>/...` mirrors `desktop/<layer>/...`; split files keep the module prefix; no colocated test; no snapshot test. |

#### 4A.3 Naming and Readability

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Naming conventions** | ✅ PASS | `*.test.ts` and `*.test.tsx`. |
| **Docstrings/comments** | ✅ PASS | Fakes and harnesses documented. |

#### 4A.4 Running the Toolchain

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use the launcher locally** | ✅ PASS | **Command:** `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage ...`<br>**Result:** 202 passed |
| **No Alternative Test Runners** | ✅ PASS | Only Jest for TypeScript. |

---

## 5. Test Coverage Detail

### Added test modules (selected)

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `tests/desktop/main/sidecar-lifecycle.{handshake,health,restart,shutdown}.test.ts` | Unit: state machine | `sidecar-lifecycle.ts` 176/176 lines, 67/67 branches | ✅ |
| `tests/desktop/main/lifecycle-status.test.ts` | Unit: projection, handshake reader, restart policy | `lifecycle-status.ts` 22/22, 17/17 | ✅ |
| `tests/desktop/main/json-rpc-client.test.ts` | Unit: correlation, timeout, malformed lines, exit | `json-rpc-client.ts` 46/46, 18/18 | ✅ |
| `tests/desktop/main/ipc-handlers.test.ts`, `ipc-handlers.dialogs.test.ts` | Unit: sender, allowlist, params, state, dialogs | `ipc-handlers.ts` 45/45, 24/24 | ✅ |
| `tests/desktop/main/index.test.ts` | Entry wiring with mocked `electron` and `node:child_process` | `index.ts` 47/47, 4/4 | ✅ |
| `tests/desktop/preload/create-bridge.test.ts`, `index.test.ts` | Bridge members, payload-only listeners, single expose | `create-bridge.ts` 39/39, 28/28; `preload/index.ts` 3/3 | ✅ |
| `tests/desktop/contracts/protocol-v1.contract.test.ts` | Contract: ajv draft 2020-12 over examples and typed fixtures; set equality | `v1-methods.ts`, `channels.ts` | ✅ |
| Renderer tests (`quicken-helper-client`, `sidecar-status-store`, `sidecar-status-banner`, `app.status-banner`) | jsdom component and store tests | 22/22, 29/29, 18/18, `app.tsx` 13/13 | ✅ |

**Coverage:** 617/617 lines and 299/299 branches of the TypeScript production files.

**Not covered:** none of the added production lines or branches.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 202 Jest; 1465 pytest | ✅ |
| Tests Passed | 202 (100%); 1465 (100%) | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | Jest 2.077 s; pytest 11.46 s | ✅ Fast |
| Average Time per Test | about 0.01 s (Jest) | ✅ Fast |
| Discovery Time | not recorded | ✅ |
| Functions/Classes Tested | every exported function and class has a direct test | ✅ |
| Test File Size | largest test file 376 logical lines | ✅ PASS (none at or above 700) |
| Code Coverage (if applicable) | TypeScript 100% lines, 100% branches | ✅ |

---

## 7. Code Quality Checks

**For TypeScript:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Prettier | `npm run format:check` | all files formatted | ✅ |
| ESLint | `npm run lint` | 0 errors, 0 warnings | ✅ |
| tsc | `npm run typecheck` | 0 errors | ✅ |
| dependency-cruiser | `npm run lint:arch` | 0 violations | ✅ |
| Jest | launcher `jest --coverage` | 202 passed; per-file thresholds met | ✅ |
| Desktop build | `npm run build:desktop` | `dist/desktop/main.cjs`, `dist/desktop/preload.cjs` produced; preload requires only `electron` | ✅ |

**For Python (regression):**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | 194 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | All checks passed | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings | ✅ |
| Pytest Tests | launcher `pytest` | 1465 passed | ✅ |

**Notes:**
Static stages were read from the final-QC artifacts and were not re-run by the reviewer.

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| desktop / TypeScript toolchain (local equivalent) | pass | Prettier, ESLint, tsc, dependency-cruiser clean; Jest 202 passed, all files 100% lines / 100% branches | 011ae8e45984f7a13e32b5025f4437bc899614fa | `evidence/qa-gates/final-qc-typescript-static.2026-12-03T09-38.md`; `evidence/qa-gates/final-qc-jest.2026-12-03T09-38.md`; reviewer read of `coverage-summary.json` |
| quality-checks7 / Python 3.13 static (local equivalent) | pass | Black 194 unchanged; Ruff 0; Pyright 0 errors | 011ae8e45984f7a13e32b5025f4437bc899614fa | `evidence/qa-gates/final-qc-python.2026-12-03T09-46.md` |
| quality-checks7 / Code Quality & Tests (3.13) (local equivalent) | pass | pytest 1465 passed | 011ae8e45984f7a13e32b5025f4437bc899614fa | `evidence/qa-gates/final-qc-python.2026-12-03T09-46.md` |
| Enforce Python coverage thresholds (step) | pass | no Python file changed; CI result pending the pull request | 011ae8e45984f7a13e32b5025f4437bc899614fa | No CI run: `gh pr list --head feature/desktop-electron-shell-46` returns none and `git ls-remote origin` shows no remote branch; AC-17 is orchestrator-owned |

The reviewed head from `git log -1` is `011ae8e45984f7a13e32b5025f4437bc899614fa`; `artifacts/pr_context.summary.txt` was generated at 2026-12-03 09:48:01 UTC at the same head. `ci.yml` runs on `pull_request` to `epic/**`, so CI will run once the pull request is opened.

---

## Evidence Location Compliance

- `git diff --name-only 9168b6d..011ae8e` lists 108 paths and none under `artifacts/` (reviewer scan). All feature evidence is under `.dev/active/0046-desktop-electron-shell/evidence/<kind>/`.
- `validate_evidence_locations.py --root .` could not run: the repository has no copy of the script. The manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside the coverage output (`artifacts/typescript/coverage/`). `.push-down-manifest.json` is not in the branch diff. `jest.config.cjs` `collectCoverageFrom` is unchanged (`desktop/**/*.{ts,tsx}` excluding only `.d.ts`); the two type-only modules are not excluded by configuration and report no statements, which `general-unit-test.md` permits for type-only modules. Verdict: PASS.

## Dependency Change

- Development: `electron` `^45.6.0` and `ajv` `^8.20.0` (owner-authorized in spec `## Dependencies`), and `@types/node` `^24.19.4` (spec decision 16 requires a root `@types/node` compatible with Electron's own; `npm ls @types/node --all` shows one version). `ajv-formats` is not added because no v1 schema uses `format` (`dependency-check.2026-12-03T08-54.md`).
- The PR body statements are drafted in `evidence/other/pr-statements.2026-12-03T09-39.md`; the PR body itself is AC-18, orchestrator-owned and pending. Verdict: PASS for the branch; PR body pending.

## Other Workflow Rules

- `modified-workflow-needs-green-run`: not triggered; no file under `.github/` is in the diff.
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- Epic owner constraints (D6, D7, D8, D10): no production file excluded from coverage; entries `desktop/main/index.ts` (91 lines of wiring) and `desktop/preload/index.ts` (one statement) are thin; tests use injected timers and clock, no temporary files, real waits, network, display, or Electron launch; no personal name or absolute host path in the added lines (reviewer scan of the diff excluding `package-lock.json`: only synthetic test paths such as `C:/data` and `C:\apps\quicken`, and the GitHub account name inside quoted merge-commit subjects in `upstream-presence.2026-12-03T08-51.md`); the Tk modules `merge_tab.py`, `convert_tab.py`, `app.py`, and `scaling.py` are unchanged (`git diff --name-only 9168b6d..HEAD -- quicken_helper`: empty); new dependencies drafted for the PR body.
- Harness-managed files: `.claude/agent-memory/atomic-executor/MEMORY.md` and `project_jest_full_coverage_compare.md` are changed; neither is a key of `.push-down-manifest.json` (reviewer Grep). `AGENTS.md`, `.claude/rules/`, and `.claude/skills/` are not in the diff.
- Owner directives: the delegation carries no `Owner directives:` block; no decision is recorded.

---

## 8. Gaps and Exceptions

### Identified Gaps

- Blocking (code review finding 1): `vite.config.ts` sets no `base`, so the built `dist/renderer/index.html` loads `/assets/index-<hash>.js`; under `loadFile` (`desktop/main/index.ts` line 71) this resolves to the file-system root, not `dist/renderer/assets/`, and the renderer does not run. No test covers the built asset path.
- Pending (not defects): AC-17 (Python CI jobs on the PR head) and AC-18 (PR body lists the dependencies) await PR creation and S9.
- Non-blocking: findings 2-6 in `code-review.2026-12-03T09-52.md`.

### Approved Exceptions

- Ajv options `allowUnionTypes: true`, `strictTypes: false`, `strictRequired: false` beside `strict: true`: recorded deviation; the merged schemas belong to the sidecar child and are outside this branch's scope; `strictSchema` stays on, so an unknown `format` keyword still throws.
- Per-file threshold entries read the figures from `CLAUDE.md` instead of literals: recorded deviation; values are 85 and 75.
- Lifecycle split into `lifecycle-status.ts`: recorded file-size contingency.
- Preload runtime shape guards: recorded deviation; avoids type assertions banned by the ESLint configuration.
- No baseline entry, production suppression, or coverage exclusion was added.

### Removed/Skipped Tests

- None removed and none skipped. Pre-existing test files are unchanged.

---

## 9. Summary of Changes

The branch delivers the Electron main process, sandboxed preload bridge, shared protocol and IPC types, renderer client, status store, and status banner of epic #44, with a tested sidecar lifecycle (D8), D7 window and IPC security, ajv contract pinning of the hand-written types (D2), and 100% line and branch coverage on every production file. One runtime defect in how the built renderer resolves its script under `file://` blocks the development entry point.

---

## 10. Compliance Verdict

### Overall Status: ⚠️ PARTIALLY COMPLIANT

All policy rows pass: typing, determinism, suppressions, boundaries, coverage, file size, evidence locations, and epic constraints. The verdict is partial because of one blocking correctness finding in the delivered runtime path (code review finding 1), which requires remediation before the pull request.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: issue, spec, user story, research, plan present
- ✅ Design Principles: pure modules behind thin entries; ports for I/O
- ✅ Module & File Structure: largest covered file 466 logical lines
- ✅ Naming, Docs, Comments: TSDoc on exported API
- ✅ Toolchain Execution: clean restart pass
- ✅ Summarize & Document: scope check, deviation records, PR statements

#### Language-Specific Code Change Policy (Section 3)

**For TypeScript:**
- ✅ Tooling & Baseline: Prettier, ESLint, tsc, dependency-cruiser clean
- ✅ Design & Typing: no `any`; discriminated unions; six authorized test-only suppressions
- ✅ Error Handling: typed outcomes; fail-fast bridge lookup

#### General Unit Test Policy (Section 1)
- ✅ Core Principles: independent, isolated, deterministic
- ✅ Coverage & Scenarios: 100% / 100% per file; no regression
- ✅ Test Structure: AAA
- ✅ External Dependencies: none; no temporary files
- ✅ Policy Audit: this document

#### Language-Specific Unit Test Policy (Section 4)

**For TypeScript:**
- ✅ Framework & Scope: Jest with per-file thresholds
- ✅ Test Style & Structure: mirrored; mocks reset
- ✅ Naming & Readability: descriptive names
- ✅ Toolchain: launcher

---

### Metrics Summary

- ✅ 202/202 Jest tests and 1465/1465 pytest tests passing (100%)
- ✅ TypeScript 100% line and 100% branch per production file (thresholds 85% and 75% from `CLAUDE.md`)
- ✅ File size: largest covered file 466 logical lines
- ✅ All local code quality checks passing
- ⚠️ CI not yet run (no pull request)

---

### Recommendation

**Request Changes**

1. Set `base: "./"` in `vite.config.ts` (or the equivalent relative base for the renderer build) and add a test that pins it (code review finding 1).
2. Open the pull request against `epic/gui-modernization-integration` with the dependency statements of `pr-statements.2026-12-03T09-39.md` (AC-18), then confirm the Python CI jobs at S9 (AC-17).

---

## Appendix A: Test Inventory

- Added test files (26): `tests/desktop/contracts/{package-desktop-entry,protocol-v1}.contract.test.ts`; `tests/desktop/main/{console-logger,dialog-adapter,index,ipc-handlers,ipc-handlers.dialogs,json-rpc-client,lifecycle-status,ndjson-framer,notification-forwarder,python-command,sidecar-lifecycle.handshake,sidecar-lifecycle.health,sidecar-lifecycle.restart,sidecar-lifecycle.shutdown,system-clock,system-timers,window-options}.test.ts`; `tests/desktop/preload/{create-bridge,index}.test.ts`; `tests/desktop/renderer/api/{quicken-helper-client,sidecar-status-store}.test.ts`; `tests/desktop/renderer/app.status-banner.test.tsx`; `tests/desktop/renderer/components/sidecar-status-banner.test.tsx`; `tests/desktop/shared/ipc/channels.test.ts`; `tests/desktop/shared/protocol/{json-rpc,v1-methods}.test.ts`
- Added support (7): `tests/desktop/support/{fake-child-process,fake-ipc-main,fake-ipc-renderer,fake-quicken-helper-api,fake-scheduler,ipc-handlers-harness,lifecycle-harness}.ts`
- Modified: none

---

## Appendix B: Toolchain Commands Reference

**For TypeScript:**
```bash
npm run format:check
npm run lint
npm run typecheck
npm run lint:arch
sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage
npm run build:desktop
```

**For Python:**
```bash
env -u VIRTUAL_ENV poetry run black --check .
env -u VIRTUAL_ENV poetry run ruff check --no-fix
env -u VIRTUAL_ENV poetry run pyright
env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest
```

**Reviewer verification commands:**
```bash
git merge-base origin/epic/gui-modernization-integration HEAD
git diff --stat 9168b6d15f647ae19904dc9e2b4b0d12f832f307..HEAD
git diff --name-status 9168b6d..HEAD
git diff 9168b6d..HEAD -- desktop tests/desktop | grep -nE '^\+.*(setTimeout|setInterval|Date\.now|Math\.random|useFakeTimers|tmpdir|mkdtemp|writeFile)'
grep -rn 'eslint-disable|@ts-ignore|@ts-expect-error|@ts-nocheck|: any|require(' desktop tests/desktop
git diff 9168b6d..HEAD -- . ':!package-lock.json' | grep -niE '^\+.*(<owner-pattern>|users[/\\]|[a-z]:[/\\])'
python -I <scratch>/cov.py artifacts/typescript/coverage/coverage-summary.json
cat dist/renderer/index.html   # script src="/assets/index-<hash>.js"
gh pr list --head feature/desktop-electron-shell-46 --state all
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-03  
**Policy Version:** Current (as of audit date)
