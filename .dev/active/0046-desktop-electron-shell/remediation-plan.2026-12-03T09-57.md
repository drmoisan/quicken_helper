# desktop-electron-shell - Remediation Plan (R1, cycle 1)

- **Issue:** #46
- **Parent (optional):** epic gui-modernization (epic issue #44)
- **Owner:** repository owner
- **Last Updated:** 2026-12-03T09-57
- **Status:** Draft
- **Version:** 1.0
- **Work Mode:** full-feature
- **Remediation-Mode:** design
- **Inputs:** `remediation-inputs.2026-12-03T09-52.md` (primary), `policy-audit.2026-12-03T09-52.md`, `code-review.2026-12-03T09-52.md`, `feature-audit.2026-12-03T09-52.md`, `spec.md`, `user-story.md`, and the completed plan `plan.2026-12-03T01-04.md` (all in `FEATURE`); epic decision D10 of `.dev/epics/gui-modernization/epic.md` (no build or Electron launch inside a test).

## Required References

- Policy reading order: `.claude/skills/policy-compliance-order/SKILL.md`; rules `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/typescript.md`, `.claude/rules/typescript-suppressions.md`, `.claude/rules/tonality.md`.
- Tool routes, the test-execution launcher (the `jest` suite; exit 75 is a queue timeout, re-run after the holder finishes), npm and git command forms, and command-text restrictions are owned by `.claude/skills/execution-environment/SKILL.md` and the `test-execution-policy` skill; this plan does not restate them. Evidence conventions: `.claude/skills/evidence-and-timestamp-conventions/SKILL.md`. Test cadence and the remediation gate form: `## Test Cadence (Mandatory)` of `.claude/skills/atomic-plan-contract/SKILL.md`.

## Remediation Scope

- **F1 (blocking, renderer-assets-not-loadable-under-loadFile):** `vite.config.ts` uses the Vite default base, so the built `dist/renderer/index.html` references root-absolute `/assets/` URLs, which `loadFile` in `desktop/main/index.ts` (`onReady`, the `indexPath` constant) resolves against the file-system root. The fix sets `base: "./"` in the renderer configuration, pins it with a contract test, and records the built `index.html` asset references.
- **N1 (non-blocking note):** `tests/desktop/main/index.test.ts` (`describe("desktop main entry")`, its `beforeEach`) calls `jest.useFakeTimers()`, which spec `## Design Decisions` row 11 reserves for `system-timers.test.ts` and `system-clock.test.ts`. The call is not trivially replaceable with the fake scheduler of `tests/desktop/support/fake-scheduler.ts`: `desktop/main/index.ts` imports `systemTimers` at module scope and passes it to `SidecarLifecycle` in `onReady`, so injecting the fake scheduler would change the entry's composition (decision 7 keeps the entry as thin wiring). The test stays unchanged and a deviation record is written.
- Other non-blocking notes of the remediation inputs (spawn `error` state naming, Ajv strict sub-options, AC-17 and AC-18) are informational or orchestrator-owned and are out of scope.

## Execution Terms

- `FEATURE` is `.dev/active/0046-desktop-electron-shell`. `SCRATCH` resolves to `<session scratchpad>/issue-46/`; helper files are named `issue-46-<purpose>.<ext>`. Artifacts record the token `SCRATCH`, never a host path.
- `BASE` is the output of `git merge-base origin/epic/gui-modernization-integration HEAD`. The executor does not commit, push, or open pull requests. Scope checks pair a `BASE`-anchored `git diff --name-status` with `git status --porcelain`, because the new test file stays untracked.
- Runtime tiers: jest=CURRENT, pytest=CURRENT. The test tasks of each suite follow the cadence that the Runtime tiers: line of the planner prompt names for that suite, as `### Runtime Tiers` in the `atomic-plan-contract` skill states; no T4 confirmation pass or T6 CI coverage gate applies.
- `Phase 0 baseline`: this cycle runs no full test suite in Phase 0. The orchestration's `Phase 0 baseline` artifact is `FEATURE/evidence/baseline/jest-coverage-baseline.2026-12-03T08-53.md`; the last full coverage figures of cycle 0 are in `FEATURE/evidence/qa-gates/coverage-per-file.2026-12-03T09-38.md`.
- Evidence: every artifact is `FEATURE/evidence/<kind>/<name>.<timestamp>.md` with the UTC write time and carries `Timestamp:`, `Command:`, `EXIT_CODE:`, `Output Summary:`; a consumer selects the lexicographically greatest `<name>.*.md`. Task checks write `FEATURE/evidence/other/task-check.P<N>-T<M>.<timestamp>.md`.
- Python scope: no Python file, `pyproject.toml`, or `poetry.lock` changes; pytest records `no selected tests` in every gate.
- Code rules: ES modules only; a suppression uses the single-line `// eslint-disable-next-line <rule> -- <reason>` form only; the test reads a committed file with `node:fs`, writes no file, builds nothing, and launches no process (D10).

### Test Selections

- Task selection: each test file the task creates, plus every test that reads a changed configuration path. A search of `tests/` for `vite.config` returns no match, and a search for `vite` matches only `tests/desktop/contracts/package-desktop-entry.contract.test.ts` (test `defines build:desktop and desktop:start`), which asserts the `build:desktop` script text of `package.json`, not `vite.config.ts`; its disposition is unchanged because unaffected, since this cycle does not edit `package.json`. The selection of [P1-T1] and [P1-T2] is therefore `tests/desktop/contracts/renderer-build-base.contract.test.ts` alone.
- Task-check form: Prettier check, ESLint, and the type check on the task's files, then the launcher `jest` suite over the selection.

## Stop Conditions

`BLOCKED` is reported only before [P0-T1]. From [P0-T1] on, each of these stops execution and is recorded in `FEATURE/evidence/other/execution-stop.<timestamp>.md`: a launcher refusal (`TEST_EXECUTION_POLICY_BLOCKED:`); a failing test that cannot be fixed within the task's file set; a type error that needs a suppression; `npm run build:desktop` exiting non-zero after the `base` edit; absent self-review templates under `SCRATCH/templates/`.

## Implementation Plan (Atomic Tasks)

### Phase 0 — Static Baselines

- [x] [P0-T1] Capture the TypeScript static baselines of this cycle, one artifact per step under `FEATURE/evidence/remediation-baseline/`: `ts-format-baseline.<timestamp>.md` (the `format:check` script), `ts-lint-baseline.<timestamp>.md` (the `lint` script), `ts-typecheck-baseline.<timestamp>.md` (the `typecheck` script), and `ts-boundaries-baseline.<timestamp>.md` (the `lint:arch` script). Each `Output Summary:` cites `FEATURE/evidence/baseline/jest-coverage-baseline.2026-12-03T08-53.md` as the orchestration's `Phase 0 baseline`; no test suite runs in this task.
  - Acceptance: four artifacts exist, each with the exit code and finding count of its step; drift is recorded, not fixed.

### Phase 1 — Renderer Relative Base and Evidence

- [x] [P1-T1] [expect-fail] Create `tests/desktop/contracts/renderer-build-base.contract.test.ts`, following the shape of `package-desktop-entry.contract.test.ts` (a helper that reads the root `vite.config.ts` resolved from `__dirname` with `readFileSync`, the same single-line `security/detect-non-literal-fs-filename` suppression with a `-- <reason>` suffix, Arrange-Act-Assert, `afterEach` calling `jest.resetAllMocks()`). The test reads the configuration text rather than importing it, because the Jest transform emits CommonJS and `vite` and `@vitejs/plugin-react` are ESM packages that the import would load. Tests: `renderer Vite configuration sets a relative base`, asserting that the text has a line matching `^\s*base: "\./",?$` (multiline), the form Prettier produces for `base: "./"`; and `renderer Vite configuration writes to dist/renderer`, asserting a line matching `^\s*outDir: "\.\./\.\./dist/renderer",?$`, the directory from which `desktop/main/index.ts` builds `indexPath`. Run the task check and record the fail-before run in `FEATURE/evidence/regression-testing/renderer-base-fail-before.<timestamp>.md`.
  - Acceptance: Prettier, ESLint, and the type check exit 0 on the new file; the launcher `jest` run over the file reports exactly one failure, `renderer Vite configuration sets a relative base`, and `renderer Vite configuration writes to dist/renderer` passes; the artifact names the failing test and its assertion message.
- [x] [P1-T2] Edit `vite.config.ts`: add `base: "./"` to the object passed to `defineConfig`, with a one-line comment stating that the renderer is loaded through `loadFile` under `file://`, so asset URLs must be relative to `index.html`; `root`, `plugins`, and `build` are unchanged. Run the task check over the selection of `### Test Selections` (`tests/desktop/contracts/renderer-build-base.contract.test.ts`).
  - Acceptance: `git diff BASE -- vite.config.ts` adds only the `base` line and its comment; the task check exits 0 with both tests of `renderer-build-base.contract.test.ts` passing (F1).
- [x] [P1-T3] Run `npm run build:desktop` and record `FEATURE/evidence/qa-gates/renderer-build-base.<timestamp>.md`: the build exit code; a Grep of `dist/renderer/index.html` for the literal `./assets/` with its match lines; a Grep of the same file for the literal `"/assets/` with its match count; and `git status --porcelain` filtered for `dist/`.
  - Acceptance: the build exits 0; the `./assets/` Grep has at least one match (the script tag of the renderer entry); the `"/assets/` Grep has zero matches; `git status --porcelain` lists no `dist/` path, because `.gitignore` holds `/dist/` (F1).
- [x] [P1-T4] Write `FEATURE/evidence/other/deviation-index-fake-timers.<timestamp>.md` for N1: `Timestamp:`, `Command:` (the Grep of `tests/desktop/` for `useFakeTimers`), `EXIT_CODE:`, `Output Summary:` listing the three matching files (`system-timers.test.ts`, `system-clock.test.ts`, `index.test.ts`), the rule (spec `## Design Decisions` row 11), the reason the `index.test.ts` call is kept (module-scope `systemTimers` import in `desktop/main/index.ts`; the fake scheduler cannot be injected without changing the entry's composition), the containment (`jest.useRealTimers()` in its `afterEach`; no production file uses fake timers), and `Severity: Minor, non-blocking`.
  - Acceptance: the artifact exists with the four fields and the three file names; `tests/desktop/main/index.test.ts` is unchanged since the reviewed head (`git status --porcelain` lists no `tests/desktop/main/index.test.ts` path).
- [x] [P1-T5] [phase-gate] Run the remediation gate in phase-gate form: the `format:check` script (Prettier prints `All matched files use Prettier code style!`), the `lint` script, the `typecheck` script, the `lint:arch` boundary script (stage 4), then the unit stage over the union of the cycle's task selections in coverage mode with the `json-summary` and `text` reporters (stage 5; stage 6 is the contract tests inside it); pytest records `no selected tests`. Coverage scope: `jest.config.cjs` holds a glob `coverageThreshold` entry over `./desktop/**/*.{ts,tsx}` and 22 per-file entries, and `collectCoverageFrom` reports unimported files at 0%, so a coverage-mode run over the cycle's union alone fails the thresholds of files the cycle did not change. The unit stage therefore extends the union to every test file under `tests/desktop/`; record the reason in `FEATURE/evidence/other/deviation-remediation-gate-coverage-scope.<timestamp>.md`. Then run `SCRATCH/issue-46-coverage.mjs` (re-created per [P0-T3] of `plan.2026-12-03T01-04.md` when absent) with `--files` over the 22 per-file entries. Record `FEATURE/evidence/qa-gates/phase-gate.P1.<timestamp>.md` with the union, the rule that produced it, each stage's command and exit code, and a per-file table set beside the figures of `coverage-per-file.2026-12-03T09-38.md` and the totals and four existing files of the `Phase 0 baseline` artifact.
  - Acceptance: every stage exits 0 in one pass with no rewritten file; Jest reports zero failures and no threshold error; `--files` prints `PASS` for all 22 entries; no total or per-file figure is below its `Phase 0 baseline` or cycle-0 value. A failure or rewrite is fixed and the gate restarts at the format check.

### Phase 2 — Scope Check and Self-Review

- [x] [P2-T1] Record `FEATURE/evidence/qa-gates/scope-check.<timestamp>.md` after [P1-T5]: `git diff --name-status BASE` with `git status --porcelain`; `git diff --name-only BASE -- quicken_helper pyproject.toml poetry.lock`; logical line counts of `vite.config.ts` and `tests/desktop/contracts/renderer-build-base.contract.test.ts`.
  - Acceptance: relative to the scope recorded in cycle 0, the only added paths are `vite.config.ts`, `tests/desktop/contracts/renderer-build-base.contract.test.ts`, and files under `FEATURE`; the Python diff is empty; both files are below 500 logical lines.
- [x] [P2-T2] Self-review: walk the policy-audit, code-review, and feature-audit templates staged by the orchestrator under `SCRATCH/templates/` (`.dev/templates/policy_audit/` does not exist in this repository) against the diff from `BASE` plus working-tree changes, and write a new `FEATURE/evidence/qa-gates/self-review.<timestamp>.md` with one PASS, FAIL, or N/A row per checklist item, a row that closes F1 citing `renderer-build-base.contract.test.ts` and the `renderer-build-base` evidence, and a row for N1 citing the deviation record.
  - Acceptance: no FAIL row; a FAIL is fixed, the gate of [P1-T5] re-runs, and the self-review is rewritten. Absent templates stop the task per `## Stop Conditions`.

## Acceptance Traceability

| ID | Requirement | Implementing task | Named test or check that fails when unmet |
|---|---|---|---|
| F1-BASE | Renderer build uses a relative base | [P1-T2] | `renderer Vite configuration sets a relative base` |
| F1-TEST | Contract test pins the base without a build or launch (D10) | [P1-T1] | fail-before record `renderer-base-fail-before`; task check of [P1-T2] |
| F1-BUILD | Built `index.html` references `./assets/` | [P1-T3] | `./assets/` and `"/assets/` Greps in `renderer-build-base` evidence |
| F1-COV | Every per-file coverage entry stays at or above 85% line and 75% branch | [P1-T5] | Jest thresholds and `--files` in the remediation gate |
| N1 | Deviation record for `jest.useFakeTimers()` in `index.test.ts` | [P1-T4] | `deviation-index-fake-timers` artifact; self-review row |
| S1 | Disposition of existing tests that read `vite.config.ts` | `### Test Selections` | search result: no reader; `package-desktop-entry.contract.test.ts` unchanged and in the gate run |

## Pre-Mortem

- Review checklists: [P2-T2] walks the three templates; the only suppression is the single-line `security/detect-non-literal-fs-filename` form with a reason, matching the existing contract test; no `require` appears in TypeScript source.
- Coverage: no production file in the coverage population (`desktop/**`) changes; `vite.config.ts` is outside `collectCoverageFrom`. [P1-T5] runs coverage mode over every `tests/desktop/` file because the per-file and glob thresholds of `jest.config.cjs` fail on a partial run, records that deviation, and compares the 22 per-file entries and totals with the `Phase 0 baseline` artifact and the cycle-0 figures; no file is excluded.
- Mirror parity: not applicable; no file under `.claude/`, `.agents/`, `.codex/`, `.github/`, or a bundle changes, and no fact of the execution-environment brief changes, so no brief-update task is needed.
- File size: the change adds one key to `vite.config.ts` and one test file of two tests; [P2-T1] measures both.
- Test isolation: Jest runs through its normal parallel workers via the launcher, re-run only after a fix; the new test only reads a committed file with `node:fs`, creates no temporary file, and runs no build or Electron (D10). `Invoke-PoshQCParallelTest` is not applicable (no PowerShell change); the `pytest -n auto` gate is not run because no Python file changes, and pytest records `no selected tests`.
- CI-only behavior: the test resolves `vite.config.ts` from `__dirname` with `path.resolve`, so it holds on Linux and Windows runners; the regular expressions tolerate a trailing comma and indentation, and Prettier fixes the quote style; `dist/` is gitignored, so the build in [P1-T3] leaves no tracked output.
- Evidence: every artifact is under `FEATURE/evidence/<kind>/` with the four fields and UTC write-time stamps; static baselines use `remediation-baseline/`; the fail-before record uses `regression-testing/`; deviation records use `other/`; scratch paths are recorded as `SCRATCH`.
