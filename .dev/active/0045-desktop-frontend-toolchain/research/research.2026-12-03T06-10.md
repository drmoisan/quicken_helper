# Research: desktop-frontend-toolchain (Issue #45)

- Epic: gui-modernization (issue #44), wave 0, decisions D6 and D11 of `.dev/epics/gui-modernization/epic.md`.
- Mode: preparation. Research only; no source, configuration, or workflow file was changed.
- Filename stamp: the researcher has no clock tool; the stamp `2026-12-03T00-00` is a placeholder for the orchestrator to replace with a clock-read UTC value.

## Current State

### `.github/workflows/ci.yml`

- Triggers: `push` to `main`, `pull_request` to `main` and `epic/**`, `workflow_dispatch`. No `merge_group`, no path filters, no change-scope job. Default shell `bash`. Concurrency cancels superseded pull-request runs only.
- Jobs (id / check name / runner):
  - `workflow-lint` / `Workflow lint` / `ubuntu-latest`: actionlint 1.7.12, step `Require commit-SHA pinned actions`, step `Validate dependabot.yml` (`check-jsonschema==0.40.0 --builtin-schema vendor.dependabot`).
  - `static-checks` / `quality-checks7 / Python 3.13 static` / `ubuntu-latest`: `poetry check --lock`, Black, Ruff `--no-fix`, Pyright.
  - `quality-checks` / `quality-checks7 / Code Quality & Tests (3.13)` / `windows-latest`: pytest with coverage, step `Enforce Python coverage thresholds` (inline Python heredoc reading `CLAUDE.md` with the regex `^- {metric} coverage >= (\d+(?:\.\d+)?)%`), artifact upload `python-coverage`.
  - `full-run-marker` / `CI full run` / `ubuntu-latest`: `needs: [workflow-lint, static-checks, quality-checks]`.
  - `ci-required-gate` / `CI Required Gate` / `ubuntu-latest`: `if: always()`, `needs: [workflow-lint, static-checks, quality-checks, full-run-marker]`. The gate is an inline bash step that passes `toJSON(needs)` through `jq` and fails when any needed job result is not `success`. It has no helper script and no job-name list, so adding a job requires only the `needs:` edit.
- SHA pinning: the pin step greps every `uses:` line in `.github/workflows/*.yml` and requires `@<40 hex> # vN[.N...]`. Pins in use: `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1`, `actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0`, `actions/cache@55cc8345863c7cc4c66a329aec7e433d2d1c52a9 # v6.1.0`, `actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2`.
- `actions/setup-node` is not referenced anywhere in the repository (search for `setup-node` and `node-version` outside `extensions/` returned no match). The GitHub releases API reports `v7.2.0` as the latest release (published 2026-12-02). The delegation prompt names v4; the repository already uses v7-generation pins for the other `actions/*` references, so v7 is the consistent choice. ORCHESTRATOR/EXECUTOR TO CONFIRM: resolve the commit SHA of the chosen tag at execution time (`gh api repos/actions/setup-node/git/ref/tags/v7.2.0`, dereferencing an annotated tag) and write it with a `# v7.2.0` comment.
- No test pins the workflow: a search of `tests/` for `workflows`, `dependabot`, `package.json`, and `node_modules` matched only `tests/controllers/test_match_excel_workflows.py`, which is unrelated. No `.github/workflows/README.md` exists. The other workflow, `.github/workflows/devcontainer-ci.yml`, is not affected.

### `.github/dependabot.yml`

One `multi-ecosystem-groups.all-dependencies` group (weekly, Monday 07:00 `Etc/UTC`, `target-branch: main`) with four `updates` entries (`pip`, `github-actions`, `pre-commit`, `devcontainers`), each `directory: "/"`, `patterns: ["*"]`, `multi-ecosystem-group: all-dependencies`. An `npm` entry of the same shape is the only change. The file takes effect only from the default branch (`master`), as `docs/developer-tooling.md` states.

### Rules that govern the new TypeScript code

- `.claude/rules/typescript.md`: scripts `format`, `lint`, `typecheck`, `test:unit`; coverage script `test:unit:coverage` running `node run-jest.cjs --coverage`; ES modules only in sources (no `require`/`module.exports`); kebab-case filenames; test files `*.test.ts`; `afterEach(() => { jest.resetAllMocks(); })`; Jest fake timers; `Date`, `Math.random`, `setTimeout` behind injected `Clock`/`Random`. ESLint stack: `typescript-eslint` strict-type-checked plus stylistic-type-checked, `parserOptions.project = true`, error-level `no-floating-promises`, `no-misused-promises`, all `no-unsafe-*`, required plugins `eslint-plugin-office-addins`, `eslint-plugin-promise`, `eslint-plugin-security`, `eslint-plugin-import`, and a `no-restricted-syntax` ban on `Date.now`, `setTimeout`, `setInterval`, `Math.random` outside an infrastructure allowlist. Coverage: 85% line / 75% branch (thresholds from root `CLAUDE.md` govern); type-only files may be omitted.
- `.claude/rules/typescript-suppressions.md`: only `// eslint-disable-next-line <rule> -- <reason>` and `// @ts-expect-error -- <reason>` are pre-authorized; file-level disables, `@ts-ignore`, and `@ts-nocheck` are prohibited.
- `.claude/rules/architecture-boundaries.md`: `dependency-cruiser` with `.dependency-cruiser.cjs`; a non-zero violation count fails the stage. Its numbered assertions and layer examples (`src/taskpane/`, Office.js, VSTO) describe an Office add-in product and have no counterpart here; the D6 layer rules are the applicable boundary set.
- `.claude/rules/general-unit-test.md`: no temporary files in tests; tests mirror production under `tests/`; coverage tooling may exclude `tests/**` and config files only.
- All seven rule files above, `AGENTS.md`, `.claude/skills/execution-environment/SKILL.md`, and every file under `.claude/skills/test-execution-policy/` are keys of `.push-down-manifest.json` and must not be edited by hand. `CLAUDE.md`, `docs/`, `.github/`, `.gitignore`, `pyproject.toml`, and `config/file-size-baseline.json` are not manifest keys.

### Test-execution launcher

- `.claude/skills/test-execution-policy/SKILL.md` lists the built-in suite `jest` as `node run-jest.cjs` in the repository root. `config/test-execution-policy.json` does not exist in this repository (the `config/` folder holds `blast-radius.json`, `file-size-baseline.json`, and three orchestration files), so the defaults apply and no configuration file is needed.
- The launcher appends `--testPathIgnorePatterns=` words for `/node_modules/`, `/out/`, and the lane suffixes; `run-jest.cjs` must forward its arguments to Jest unchanged.
- `Invoke-TestSuite.ps1` classifies a jest run as `selection` when an argument is `-t`, `--testPathPattern...`, or a `*.test.ts(x)` operand, otherwise `full`.
- The PreToolUse hook denies a direct `node run-jest.cjs`, a Jest package path, and an npm `test` script locally; local Jest runs use `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest` (coverage: append `--coverage`). The hook does not run in CI, so the CI job calls the npm scripts.
- No `run-jest.cjs` exists anywhere in the repository; the executor authors it.

### Python toolchain exposure

- Pyright (`[tool.pyright]` in `pyproject.toml`) sets an explicit `exclude` list. An explicit `exclude` replaces Pyright's default exclusions (`**/node_modules`, `**/__pycache__`, `**/.*`), so `node_modules` must be added to that list; otherwise Pyright analyzes any `.py` file shipped inside an npm package.
- Black: `extend-exclude = '^/(\.claude|\.agents|\.codex|artifacts)/'` and no `exclude`, so Black also honors `.gitignore`; adding `/node_modules/` to `.gitignore` and `node_modules` to `extend-exclude` makes the exclusion explicit.
- Ruff: `extend-exclude` keeps Ruff's defaults, which include `node_modules`; no change is required.
- pytest: `testpaths = ["tests"]`; `tests/desktop/` will contain no `.py` files, and the default `norecursedirs` includes `node_modules`. Coverage `source = ["quicken_helper"]` is unaffected. No Python test walks the tree (`rglob`, `os.walk`, `glob(` have no match in `tests/`).
- `.pre-commit-config.yaml` hooks are Python-typed and unaffected.
- `.gitignore` lacks `node_modules/`, `dist/`, and a TypeScript coverage path.
- No `.gitattributes` exists, so line endings on a Windows checkout follow the runner's `core.autocrlf=true`.

### Files that state CI shape or toolchain facts

- `CLAUDE.md` `## Toolchain` (Python-only steps and coverage outputs) and `## Trunk and CI` (lists five checks and the needs of `CI full run`; Dependabot sentence says "every ecosystem").
- `docs/developer-tooling.md` `### CI jobs` ("It produces five checks" plus the five-row table), `### Dependabot` (names the four ecosystems), `### Local validation`, and `## Recommended Local Workflow`.
- `docs/archive/code-remediation-phase-0-4.archive.md` mentions the workflow; it is an archive and is not updated.
- `.claude/skills/execution-environment/SKILL.md` describes the harness source repository (it names `extensions/drm-copilot`, `_quality-checks.yml`, `root-typescript-tests`, and a 20-context ruleset, none of which exist here) and is push-down managed: not edited. `AGENTS.md` is push-down managed: not edited.

## Candidate Approaches

### A. Boundary-violation proof

1. Jest test calling the `dependency-cruiser` API over a committed fixture. dependency-cruiser is published as an ES module package, and Jest in CommonJS mode under ts-jest cannot `require` it without experimental VM modules. Rejected for this risk.
2. Committed fixture plus a dedicated `depcruise` invocation whose non-zero exit and rule name are asserted. Recommended.

Recommended form: a committed fixture `tests/desktop/architecture/fixtures/boundary-violation/desktop/renderer/imports-node-builtin.ts` that imports `node:fs`. Rules use path patterns of the form `(^|/)desktop/renderer/`, so the fixture path matches the renderer rule while the production cruise (`depcruise desktop`) never reaches `tests/`. A root script `arch:violation-fixture` runs `depcruise --config .dependency-cruiser.cjs --output-type err tests/desktop/architecture/fixtures/boundary-violation`; the CI step (bash) captures its output and exit status, fails when the exit status is 0, and fails unless the output names the rule `renderer-no-node-builtins`. Locally the executor runs the same command through a `sh SCRATCH/issue-45-...sh` script and records the output under `evidence/other/`. The fixture is excluded from `tsconfig.json`, ESLint, and Jest coverage; it needs no `@types/node` because depcruise parses it without type checking. No temporary file is created.

### B. Per-file coverage thresholds read from `CLAUDE.md`

1. Hand-written per-file `coverageThreshold` entries (the harness source repository pattern). Rejected: each new file needs an entry, and the figures would be a second copy of the thresholds.
2. `jest.config.cjs` reads `CLAUDE.md`, applies the same regex as the Python CI step, throws when a line is missing, and sets one glob key `"./desktop/**/*.{ts,tsx}"` in `coverageThreshold`. Jest applies a glob key per matched file, so every production file is held to both thresholds with no `global` key. Recommended. `collectCoverageFrom: ["desktop/**/*.{ts,tsx}", "!desktop/**/*.d.ts"]` keeps every production file in the denominator, including untested ones.

### C. Line endings on `windows-latest`

1. Prettier `endOfLine: "auto"`. Rejected: it accepts mixed endings and hides drift.
2. Scoped `.gitattributes` with `eol=lf` for `desktop/**`, `tests/desktop/**`, and the root TypeScript configuration files, with Prettier's default `endOfLine: "lf"`. Recommended: the checkout is LF on every host, so `prettier --check` agrees locally and in CI. A repository-wide `* text=auto eol=lf` is out of scope because it would renormalize Python files.

## Recommended Dependency Set

Versions read from the npm registry on 2026-12-03 (`latest` dist-tags and `peerDependencies`). Lockfile generation (`npm install`) needs network and runs at execution time; the executor records the resolved versions.

| Package | Range | Constraint that selects it |
|---|---|---|
| `typescript` | `~5.9` | `latest` is 7.0.2; `ts-jest` peers `>=4.3 <7`, `typescript-eslint` peers `>=4.8.4 <6.1.0`, `eslint-plugin-office-addins` peers `^5.4.3`. Only 5.x satisfies all three. |
| `eslint` | `^9.39` (`maintenance` tag) | `latest` is 10.16.0, but `eslint-plugin-import` 2.32.0 and `eslint-plugin-react` 7.37.5 peer at most `^9`. |
| `typescript-eslint` | `^8.74` | Flat-config package; peers ESLint 9 and TypeScript `<6.1.0`. |
| `eslint-plugin-import` | `^2.32` | Required by rule. |
| `eslint-plugin-promise` | `^7.3` | Required by rule. |
| `eslint-plugin-security` | `^4.2` | Required by rule; no peer constraint. |
| `eslint-plugin-office-addins` | `^5.0` | Required by rule (see Risks). Peers ESLint 9/10 and TypeScript `^5.4.3`. |
| `eslint-plugin-react`, `eslint-plugin-react-hooks` | `^7.37`, `^7.1` | React lint rules; both accept ESLint 9. |
| `prettier` | `^3.10` | `latest` 3.10.1. |
| `react`, `react-dom` | `^19.3` | `latest` 19.3.1. |
| `@types/react`, `@types/react-dom` | `^19` | Matches React 19; peers of Testing Library. |
| `vite` | `^8.4` | `latest` 8.4.1; engines `^20.19.0 \|\| >=22.12.0`. |
| `@vitejs/plugin-react` | `^6.3` | Peers `vite ^8.0.0`; same engine floor. |
| `jest`, `jest-environment-jsdom` | `^30.5` | Same major; jsdom environment engines include Node 22. |
| `ts-jest` | `^29.4.15` | Peers Jest `^29 \|\| ^30` and TypeScript `<7`. |
| `@types/jest` | `^30` | Jest globals for type checking. |
| `@testing-library/react`, `@testing-library/dom` | `^16.3`, `^10` | Peers React 18/19 and dom 10. |
| `@testing-library/jest-dom` | `^6` | Optional. `latest` 8.0.0 lists `vitest >=5 <6` as a peer; the executor confirms Jest support (`npm view @testing-library/jest-dom@8 peerDependenciesMeta`) before choosing 8, otherwise keeps 6.x. |
| `dependency-cruiser` | `^18.9` | Engines `^22 \|\| ^24 \|\| >=26`; supports TypeScript `<7`. |

All are development dependencies except `react` and `react-dom`, which are runtime dependencies of the renderer and are approved by D6. `package.json` declares `"engines": { "node": ">=22.12.0" }` (the Vite floor) and `"private": true`. CI uses `node-version: 22`.

## Behavior Semantics

- Success: `npm ci`, `format:check`, `lint`, `typecheck`, `lint:arch`, the violation-fixture assertion, and `test:unit:coverage` each exit 0 in the new job; the job then succeeds, and `CI full run` and `CI Required Gate` succeed only when it does.
- Failure: any Prettier difference, ESLint error (including a banned determinism call), type error, boundary violation in `desktop/`, absence of the expected fixture violation, a missing threshold line in `CLAUDE.md`, or a production file below either threshold fails the job.
- Ordering: format, lint, typecheck, architecture, test, matching the seven-stage loop of `.claude/rules/general-code-change.md`.
- Edge cases: a type-only file reports 0/0 statements, which Istanbul scores as 100%; the renderer entry `desktop/renderer/main.tsx` stays thin (it calls a tested `mount` function) and is still measured by importing it in a jsdom test after creating the root element.

## Recommended Design

### Production (TypeScript)

- `desktop/shared/clock.ts` — `Clock` interface and a pure helper, so `shared` holds executable, tested code and the determinism allowlist has a defined home if a system clock adapter is later added.
- `desktop/renderer/index.html`, `desktop/renderer/main.tsx` (entry wiring), `desktop/renderer/mount.tsx` (`mountApp(element)`), `desktop/renderer/app.tsx` (minimal component).
- `desktop/main/` and `desktop/preload/` are not created; their dependency-cruiser rules are written now and match nothing until later children.

### Configuration

- `package.json` (scripts `format`, `format:check`, `lint`, `typecheck`, `lint:arch`, `arch:violation-fixture`, `test:unit` = `node run-jest.cjs`, `test:unit:coverage` = `node run-jest.cjs --coverage`, `build:renderer` = `vite build`), `package-lock.json`.
- `run-jest.cjs`: CommonJS shim that calls `require("jest").run(process.argv.slice(2))` and sets a non-zero exit code on rejection.
- `jest.config.cjs`: `preset`/transform `ts-jest`, `testEnvironment: "jsdom"` for `*.test.tsx` (per-file docblock or `projects` split, with `node` for `tests/desktop/shared/`), `roots: ["<rootDir>/tests/desktop"]`, `testMatch: ["**/*.test.ts", "**/*.test.tsx"]`, `collectCoverageFrom` and the glob `coverageThreshold` of approach B, `coverageDirectory: "artifacts/typescript/coverage"`, reporters `text`, `json-summary`, `lcov`.
- `tsconfig.json`: `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noImplicitOverride`, `noFallthroughCasesInSwitch`, `noEmit`, `jsx: "react-jsx"`, `module: "ESNext"`, `moduleResolution: "Bundler"`, `include: ["desktop", "tests/desktop"]`, `exclude` the fixture folder. ts-jest receives an override (`module: "CommonJS"`, `moduleResolution: "Node10"`, `isolatedModules: true`), because `Bundler` resolution rejects `module: CommonJS`.
- `eslint.config.mjs`: flat config with the stacks of `typescript.md`; `languageOptions.parserOptions.project: true`; `no-restricted-syntax` selectors `MemberExpression[object.name='Date'][property.name='now']`, `MemberExpression[object.name='Math'][property.name='random']`, `CallExpression[callee.name=/^(setTimeout|setInterval)$/]`, and `MemberExpression[property.name=/^(setTimeout|setInterval)$/]`, applied to `desktop/**` and `tests/desktop/**`, with an empty, named infrastructure allowlist block; `ignores` for `node_modules`, `dist`, `artifacts`, and the fixture folder; type-aware rules disabled for `*.cjs`/`*.mjs` configuration files.
- `.prettierrc.json`, `.prettierignore` (Prettier scripts name explicit paths: `desktop tests/desktop` and the root TypeScript configuration files, so harness Markdown is never touched).
- `.dependency-cruiser.cjs`: `renderer-only-renderer-and-shared`, `renderer-no-node-builtins` (`to.dependencyTypes: ["core"]`), `preload-allowed-imports`, `main-not-renderer`, `shared-no-other-layers`, `shared-no-node-or-electron`, `no-circular`, `not-to-unresolvable`; `options.tsConfig.fileName: "tsconfig.json"`, `doNotFollow: "node_modules"`, `tsPreCompilationDeps: true`.
- `vite.config.ts` with `root: "desktop/renderer"`, `outDir` under `dist/renderer`.
- `.gitattributes` (approach C), `.gitignore` additions `/node_modules/`, `/dist/`; TypeScript coverage already falls under `/artifacts/*`.
- `pyproject.toml`: add `node_modules` to the Pyright `exclude` list and to the Black `extend-exclude` pattern.

### Tests

- `tests/desktop/shared/clock.test.ts`, `tests/desktop/renderer/app.test.tsx`, `tests/desktop/renderer/mount.test.tsx`, `tests/desktop/renderer/main.test.tsx`.
- Fixture `tests/desktop/architecture/fixtures/boundary-violation/desktop/renderer/imports-node-builtin.ts` (approach A).

### CI

- New job `typescript-checks`, name `desktop / TypeScript toolchain`, `runs-on: windows-latest`, `timeout-minutes: 15`; steps: checkout (existing pin), `actions/setup-node@<SHA> # v7.2.0` with `node-version: 22` and `cache: npm`, `npm ci`, `npm run format:check`, `npm run lint`, `npm run typecheck`, `npm run lint:arch`, the violation-fixture assertion step, `npm run test:unit:coverage`, `actions/upload-artifact` (existing pin) of `artifacts/typescript/coverage` under `if: always()`.
- Add `typescript-checks` to `needs:` of `full-run-marker` and `ci-required-gate`.
- `.github/dependabot.yml`: `npm` entry at `/` in `all-dependencies`.

### Documentation

- `CLAUDE.md` `## Toolchain` (TypeScript loop and launcher command `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest`) and `## Trunk and CI` (six checks, new needs lists, Dependabot npm).
- `docs/developer-tooling.md` `### CI jobs` (six checks and a table row), `### Dependabot` (five ecosystems), a TypeScript toolchain section, and `### Local validation`.

## Numeric Derivation Evidence

- Complete Family: jobs of `.github/workflows/ci.yml` (each produces one check; no matrix).
- Exhaustive Search Scope: the whole `jobs:` mapping of `.github/workflows/ci.yml`; no reusable workflow is called.
- Inclusion Rules: every two-space-indented key directly under `jobs:`.
- Exclusion Rules: step names and `.github/workflows/devcontainer-ci.yml`.
- Primary Search Strategy or Query Expression: enumerate job ids under `jobs:` by reading the file.
- Primary Member Set: `workflow-lint`, `static-checks`, `quality-checks`, `full-run-marker`, `ci-required-gate`.
- Primary Count: 5.
- Cross-check Search Strategy or Query Expression: enumerate job-level `name:` values (four-space `name:` lines directly after a job id) and map each to its id.
- Cross-check Member Set: `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`.
- Cross-check Count: 5.
- Member-set Comparison: one-to-one by id; the sets agree. After the change the count is 6 (adding `typescript-checks`), which is the figure `docs/developer-tooling.md` and `CLAUDE.md` must state.

## Testing Implications

- Jest is the TypeScript gate, run locally through the launcher `jest` suite and in CI through `npm run test:unit:coverage`; per-file figures come from `artifacts/typescript/coverage/coverage-summary.json`.
- Renderer tests use React Testing Library in jsdom; no snapshot tests; no real timers.
- The Python gate (`run-test-suite.sh pytest` with coverage) runs at the Phase 0 baseline and final QA to show that the `pyproject.toml` edit leaves Python results unchanged.
- The boundary violation is a recorded check (approach A), not a Jest test.

## Automation Feasibility

Every step is automatable by the executor and orchestrator. Network-dependent steps: `npm install` to create `package-lock.json` (registry access) and the `gh api` call that resolves the `actions/setup-node` tag SHA. Workflow behavior on `windows-latest` is proven only by the pull-request CI run.

## Pre-Mortem

- Review checklists: review can cite `typescript.md` for the absent `parserOptions.project`, the determinism ban, or a missing required plugin, and `typescript-suppressions.md` for any suppression; the plan carries a task that checks each `typescript.md` ESLint bullet against `eslint.config.mjs` and forbids suppressions outside the two authorized forms.
- Coverage: a production file below 85% line or 75% branch (for example the untested `main.tsx` wiring) fails Jest; the plan names one test per production file and records per-file figures from the coverage summary at final QA. The Python coverage gate must stay unchanged after the `pyproject.toml` edit.
- Mirror parity: not applicable for byte-identical mirrors, because no push-down-managed file changes; the plan must still keep `CLAUDE.md` and `docs/developer-tooling.md` consistent with `ci.yml` (job count 6, needs lists, Dependabot ecosystems) in the same change.
- File size: all new files are small; no file approaches 500 lines. `config/file-size-baseline.json` is not edited.
- Test isolation: Jest tests use fake timers, `jest.resetAllMocks()` in `afterEach`, a fresh DOM container per test, and no temporary files; the boundary fixture is committed, not generated.
- CI-only behavior: the Windows checkout converts to CRLF without `.gitattributes`, which fails `prettier --check`; `npm ci` fails when the lockfile is out of sync; an unpinned or wrongly formatted `uses:` line fails `Workflow lint`. Mitigations: approach C, lockfile generated by `npm install` and committed, pin line in the exact `@<sha> # vX.Y.Z` form.
- Evidence: local runs of the format, lint, typecheck, architecture, fixture, and Jest stages are recorded under `evidence/qa-gates/` and `evidence/other/` with `Timestamp`, `Command`, `EXIT_CODE`, and `Output Summary`; the green pull-request run of the modified workflow is recorded before merge.

## Risks

- `eslint-plugin-office-addins` is required by the push-down-managed `typescript.md` but targets Office add-ins; it pulls in `eslint-plugin-react-native`, `eslint-plugin-prettier`, and `eslint-config-prettier` as dependencies and pins TypeScript to 5.x. Installing it and enabling no Office-specific rule set satisfies the rule literally; omitting it needs a recorded owner decision. The plan should state which option is taken.
- TypeScript 7 (the current `latest`) is incompatible with ts-jest, typescript-eslint, and the office-addins plugin; a Dependabot npm group update can propose it and fail CI. An `ignore` entry for `typescript` major 6 and above in `dependabot.yml` may be warranted; the executor confirms schema acceptance.
- ESLint 10 is blocked by `eslint-plugin-import` and `eslint-plugin-react` peer ranges; the same Dependabot consideration applies.
- The local test-execution hook denies `node run-jest.cjs` and npm test scripts; executor commands must use the launcher.
- `actions/setup-node` SHA and the final npm versions are unverified until execution.
- The dev container image (`mcr.microsoft.com/devcontainers/python:3.13`) has no Node; adding Node there is out of scope and would trigger `Dev Container CI`.
- The renderer `vite build` is not part of D11's gate list; running it in CI is optional and adds time.

## Rejected Alternatives

- Jest test over the dependency-cruiser API (ES module package under CommonJS Jest).
- Hand-written per-file `coverageThreshold` entries.
- Prettier `endOfLine: "auto"`; repository-wide `eol=lf` normalization.
- TypeScript 6.x or 7.x; ESLint 10.
