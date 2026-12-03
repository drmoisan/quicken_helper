# 0045-desktop-frontend-toolchain — Spec

- **Issue:** #45
- **Parent:** epic gui-modernization (issue #44), wave 0, complexity C3
- **Owner:** repository owner
- **Last Updated:** 2026-12-03
- **Status:** Approved for planning
- **Version:** 1.0
- **Work Mode:** full-feature
- **Research:** `.dev/active/0045-desktop-frontend-toolchain/research/research.2026-12-03T06-10.md`

## Goal

Establish the TypeScript workspace, toolchain, and required CI job that later epic children (desktop-electron-shell, desktop-convert-view, and later views) build on. Epic decisions D6 (TypeScript layout) and D11 (CI) are binding. Every toolchain stage runs over real, tested production code so that each gate is proven before the shell and views arrive.

## Scope

- Root npm package (`package.json`, `package-lock.json`, `.nvmrc`) with the scripts listed under Design Decisions.
- Production code: `desktop/shared/` (a `Clock` interface and a small pure helper) and `desktop/renderer/` (Vite entry, a `mountApp` function, and one React component).
- Configuration: `tsconfig.json`, `eslint.config.mjs`, `.prettierrc.json`, `.prettierignore`, `jest.config.cjs`, `run-jest.cjs`, `.dependency-cruiser.cjs`, `vite.config.ts`, `.gitattributes`.
- Tests under `tests/desktop/` mirroring production, plus a committed boundary-violation fixture.
- CI job `typescript-checks` in `.github/workflows/ci.yml`; Dependabot `npm` entry; Python toolchain isolation (`pyproject.toml`, `.gitignore`).
- Documentation: `CLAUDE.md` (`## Toolchain`, `## Trunk and CI`) and `docs/developer-tooling.md`.

## Non-Goals

- No Electron dependency and no `desktop/main/` or `desktop/preload/` code (desktop-electron-shell).
- No sidecar protocol types, JSON Schema files, or `ajv` (D2/D3; later children populate `desktop/shared/` with protocol types).
- No change to the Tk modules `quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, or `scaling.py`.
- No edit to harness-managed files: `AGENTS.md`, `.claude/rules/`, `.claude/skills/`, or any key of `.push-down-manifest.json`.
- No Node installation in the dev container image; no repository-wide line-ending renormalization; no packaging.

## Design Decisions

| ID | Decision | Reason |
|---|---|---|
| DD1 | One root npm package, `"private": true`, `engines.node` `>=22.12.0`, `.nvmrc` containing `22`, `package-lock.json` committed. | D6 layout; `>=22.12.0` is the Vite 8 engine floor within Node 22 LTS; the lockfile makes `npm ci` reproducible. |
| DD2 | Scripts: `format`, `format:check`, `lint`, `typecheck` (`tsc --noEmit`), `lint:arch` (`depcruise desktop`), `arch:violation-fixture`, `test:unit` (`node run-jest.cjs`), `test:unit:coverage` (`node run-jest.cjs --coverage`), `build:renderer` (`vite build`). | Script names required by `typescript.md` and D6; `lint:arch` is the architecture-boundary stage; `build:renderer` costs seconds and proves the Vite entry builds. |
| DD3 | `run-jest.cjs` is a CommonJS shim that forwards `process.argv.slice(2)` to Jest unchanged and sets a non-zero exit code on failure. | The test-execution launcher invokes `node run-jest.cjs` and appends its own arguments. |
| DD4 | React 19 with matching `@types/react`/`@types/react-dom` 19. | Current stable line; Testing Library 16 peers React 18 and 19, so no constraint favors 18. |
| DD5 | TypeScript `~5.9`; ESLint `^9.39` flat config. | ts-jest, typescript-eslint, and `eslint-plugin-office-addins` reject TypeScript 7; `eslint-plugin-import` and `eslint-plugin-react` peer at most ESLint 9. |
| DD6 | `@testing-library/jest-dom` `^6`, unless the executor confirms that 8.x declares Jest support without a Vitest peer requirement. | 8.0.0 lists `vitest` as a peer; 6.x is the Jest-compatible line. |
| DD7 | ESLint: `typescript-eslint` strict-type-checked and stylistic-type-checked, `parserOptions.project: true`, error-level `no-floating-promises`, `no-misused-promises`, and every `no-unsafe-*` rule; plugins `promise`, `security`, `import`, `react`, `react-hooks` with their recommended rule sets; type-aware rules disabled for `*.cjs`/`*.mjs` configuration files. | Literal compliance with `typescript.md`; React plugins cover hook and JSX rules for the renderer. |
| DD8 | `eslint-plugin-office-addins` is installed and registered, and no Office rule set is enabled. | `typescript.md` requires the plugin; its rules target Office.js add-in hosts, which this desktop application does not use, so enabling them would add no applicable check. |
| DD9 | `no-restricted-syntax` at error level bans `Date.now`, `Math.random`, `setTimeout`, and `setInterval` (bare and member calls) in `desktop/**` and `tests/desktop/**`, with a named, empty infrastructure allowlist block. | Determinism rule of `typescript.md`; the allowlist has a defined home for a future system-clock adapter. |
| DD10 | Suppressions only in the forms `// eslint-disable-next-line <rule> -- <reason>` and `// @ts-expect-error -- <reason>`. | `typescript-suppressions.md`. |
| DD11 | `jest.config.cjs` reads `## Coverage Thresholds` of `CLAUDE.md` with the same pattern as the Python CI step, throws an error naming the metric when a line is missing, and sets one `coverageThreshold` glob key `./desktop/**/*.{ts,tsx}` (lines and branches). No `global` key and no literal threshold figure. | One source of truth for thresholds; a glob key applies per matched file, so every production file is held to both thresholds. |
| DD12 | `collectCoverageFrom: ["desktop/**/*.{ts,tsx}", "!desktop/**/*.d.ts"]`; coverage directory `artifacts/typescript/coverage`; reporters `text`, `json-summary`, `lcov`. | Every production file, tested or not, is in the denominator; output lands in the ignored `artifacts/` tree. |
| DD13 | Jest: `ts-jest` transform with a CommonJS/Node10 override, `testEnvironment` `node` for `tests/desktop/shared/` and `jsdom` for `tests/desktop/renderer/` (via `projects` or per-file docblock), `roots: ["<rootDir>/tests/desktop"]`. | `tsconfig.json` uses `moduleResolution: "Bundler"`, which rejects CommonJS output; renderer tests need a DOM. |
| DD14 | `desktop/renderer/main.tsx` only calls `mountApp(document.getElementById("root"))`; logic lives in `mount.tsx` and `app.tsx`. `main.tsx` is still measured and covered by a jsdom test. | Keeps the host-bound entry thin per the Coverage Exclusion Policy; no file is excluded. |
| DD15 | dependency-cruiser rules for all D6 layers now: `renderer-only-renderer-and-shared`, `renderer-no-node-builtins` (`dependencyTypes: ["core"]`), `preload-allowed-imports`, `main-not-renderer`, `shared-no-other-layers`, `shared-no-node-or-electron`, `no-circular`, `not-to-unresolvable`. Path patterns use `(^|/)desktop/<layer>/`. | Later children inherit the rules; main and preload rules match nothing until those layers exist. |
| DD16 | Boundary proof: committed fixture `tests/desktop/architecture/fixtures/boundary-violation/desktop/renderer/imports-node-builtin.ts` importing `node:fs`; `arch:violation-fixture` cruises only that folder; a CI bash step fails when the exit status is 0 or the output does not name `renderer-no-node-builtins`. The fixture is excluded from `tsconfig.json`, ESLint, Prettier, and Jest. | dependency-cruiser is an ES module package that CommonJS Jest cannot load without experimental flags; a committed fixture needs no temporary file. |
| DD17 | Prettier 3 defaults (`endOfLine: "lf"`); scripts name explicit paths (`desktop`, `tests/desktop`, root TypeScript/JSON configuration files). `.gitattributes` sets `eol=lf` for `desktop/**`, `tests/desktop/**`, `*.ts`, `*.tsx`, `*.cjs`, `*.mjs`, `package.json`, `package-lock.json`, `tsconfig.json`, `.prettierrc.json`, and `.nvmrc`. | The Windows runner checks out with CRLF otherwise and `prettier --check` fails; Python files are not renormalized; harness Markdown is never formatted. |
| DD18 | CI job id `typescript-checks`, name `desktop / TypeScript toolchain`, `runs-on: windows-latest`, `timeout-minutes: 15`. Steps: checkout (existing pin), `actions/setup-node` (`node-version: 22`, `cache: npm`), `npm ci`, `format:check`, `lint`, `typecheck`, `lint:arch`, violation-fixture assertion, `test:unit:coverage`, `build:renderer`, coverage artifact upload (`if: always()`, existing pin). Added to `needs:` of `full-run-marker` and `ci-required-gate`. | D11; stage order follows the toolchain loop of `general-code-change.md`; the gate step evaluates `toJSON(needs)`, so only the `needs:` edits are required. |
| DD19 | `actions/setup-node` is pinned as `@<40-hex SHA> # v7.2.0` (latest stable major), resolved with `gh api` at execution time and dereferenced when the tag is annotated. | `Workflow lint` requires the `@<sha> # vN` form; v7 matches the other `actions/*` pins. |
| DD20 | Dependabot: an `npm` entry at `/` with `patterns: ["*"]` and `multi-ecosystem-group: all-dependencies`, matching the existing entries, plus `ignore` of `version-update:semver-major` for `typescript` and `eslint`. | TypeScript 7 and ESLint 10 break peer ranges of ts-jest, typescript-eslint, office-addins, import, and react plugins and would fail CI in the grouped pull request; minor and patch updates still flow. A major upgrade becomes a deliberate change. |
| DD21 | `pyproject.toml`: add `node_modules` to Pyright `exclude` and to the Black `extend-exclude` pattern. `.gitignore`: add `/node_modules/`, `/dist/`, and `/coverage/`. | An explicit Pyright `exclude` drops its default `node_modules` exclusion; `/coverage/` guards Jest's default directory; `artifacts/typescript/coverage` is already ignored by `/artifacts/*`. |
| DD22 | Local Jest runs use `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest` (append `--coverage` for coverage); CI calls the npm scripts. | The PreToolUse hook denies direct Jest invocations locally; it does not run in CI. |

## Dependencies

Runtime (`dependencies`): `react` `^19.3` and `react-dom` `^19.3` (renderer UI library, approved by D6).

Development (`devDependencies`), each stated in the pull request body:

| Package | Range | Reason |
|---|---|---|
| `typescript` | `~5.9` | Compiler and type checker (DD5). |
| `eslint` | `^9.39` | Linter (DD5). |
| `typescript-eslint` | `^8.74` | Type-aware TypeScript rules and parser (DD7). |
| `eslint-plugin-import`, `eslint-plugin-promise`, `eslint-plugin-security`, `eslint-plugin-office-addins` | `^2.32`, `^7.3`, `^4.2`, `^5.0` | Required by `typescript.md` (DD7, DD8). |
| `eslint-plugin-react`, `eslint-plugin-react-hooks` | `^7.37`, `^7.1` | JSX and hook rules for the renderer (DD7). |
| `prettier` | `^3.10` | Formatter (DD17). |
| `vite`, `@vitejs/plugin-react` | `^8.4`, `^6.3` | Renderer build (DD2). |
| `jest`, `jest-environment-jsdom` | `^30.5` | Test runner and DOM environment (DD13). |
| `ts-jest` | `^29.4.15` | TypeScript transform for Jest (DD13). |
| `@types/jest` | `^30` | Jest global types. |
| `@types/react`, `@types/react-dom` | `^19` | React types (DD4). |
| `@testing-library/react`, `@testing-library/dom`, `@testing-library/jest-dom` | `^16.3`, `^10`, `^6` | Component tests and DOM matchers (DD6). |
| `dependency-cruiser` | `^18.9` | Architecture-boundary check (DD15). |

Resolved versions are recorded from `package-lock.json` at execution time.

## File Inventory

- New production: `desktop/shared/clock.ts`, `desktop/renderer/index.html`, `desktop/renderer/main.tsx`, `desktop/renderer/mount.tsx`, `desktop/renderer/app.tsx`.
- New tests: `tests/desktop/shared/clock.test.ts`, `tests/desktop/renderer/app.test.tsx`, `tests/desktop/renderer/mount.test.tsx`, `tests/desktop/renderer/main.test.tsx`; fixture `tests/desktop/architecture/fixtures/boundary-violation/desktop/renderer/imports-node-builtin.ts`.
- New configuration: `package.json`, `package-lock.json`, `.nvmrc`, `tsconfig.json`, `eslint.config.mjs`, `.prettierrc.json`, `.prettierignore`, `jest.config.cjs`, `run-jest.cjs`, `.dependency-cruiser.cjs`, `vite.config.ts`, `.gitattributes`.
- Modified: `.github/workflows/ci.yml`, `.github/dependabot.yml`, `pyproject.toml`, `.gitignore`, `CLAUDE.md`, `docs/developer-tooling.md`.

## Testing Strategy

- One Jest test file per production module, mirrored under `tests/desktop/`; renderer tests use React Testing Library in jsdom with a fresh container per test; no snapshot tests.
- Every test file uses `afterEach(() => { jest.resetAllMocks(); })`, Jest fake timers where time is involved, the injected `Clock`, and no temporary files.
- Coverage is enforced per production file by DD11; per-file figures are recorded from `artifacts/typescript/coverage/coverage-summary.json` at final QA.
- The boundary violation is a recorded check (DD16), with output stored under `evidence/other/`.
- Python regression: Black, Ruff, Pyright, and `run-test-suite.sh pytest` with coverage at the Phase 0 baseline and final QA show results unchanged by the `pyproject.toml` and `.gitignore` edits.
- Local stage results are recorded under `.dev/active/0045-desktop-frontend-toolchain/evidence/qa-gates/`; Windows CI behavior is proven by the pull-request run.

## CI and Documentation Changes

- `ci.yml`: job `typescript-checks` (DD18, DD19); `needs:` of `full-run-marker` and `ci-required-gate` gain `typescript-checks`.
- `dependabot.yml`: `npm` entry (DD20).
- `CLAUDE.md` `## Toolchain`: TypeScript loop order and commands, local Jest launcher command, coverage output path. `## Trunk and CI`: new check name, its runner and steps, membership in `CI full run` and `CI Required Gate`, and `npm` in the Dependabot sentence.
- `docs/developer-tooling.md`: `### CI jobs` check count and table row, `### Dependabot` ecosystem list, a TypeScript toolchain section, and `### Local validation`.

## Acceptance Criteria

- [ ] `npm ci`, `npm run format:check`, `npm run lint`, `npm run typecheck`, `npm run lint:arch`, and Jest with coverage (local launcher `run-test-suite.sh jest --coverage`; CI `npm run test:unit:coverage`) each exit 0 locally, with evidence under `evidence/qa-gates/`, and in the `desktop / TypeScript toolchain` job on the pull-request head.
- [ ] `npm run build:renderer` exits 0 locally and in the `desktop / TypeScript toolchain` job.
- [ ] A deliberate boundary violation is rejected: `npm run arch:violation-fixture` over the committed renderer fixture importing `node:fs` exits non-zero and its output names `renderer-no-node-builtins`; the CI step fails when either condition is not met; the local output is recorded under `evidence/other/`.
- [ ] `.dependency-cruiser.cjs` defines the renderer, preload, main, and shared rules of D6 plus `no-circular` and `not-to-unresolvable`, and `npm run lint:arch` over `desktop/` reports zero violations.
- [ ] `.github/dependabot.yml` lists the `npm` ecosystem at `/` in the `all-dependencies` group, with `ignore` entries for semver-major updates of `typescript` and `eslint`, and passes the `Validate dependabot.yml` step of `Workflow lint`.
- [ ] Existing Python CI jobs (`Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`) pass on the pull-request head, and local Black, Ruff, Pyright, and pytest-with-coverage results match the Phase 0 baseline.
- [ ] Every TypeScript production file under `desktop/` meets the line and branch thresholds stated in `CLAUDE.md` `## Coverage Thresholds`, enforced per file by `jest.config.cjs`; no production file is excluded from `collectCoverageFrom`.
- [ ] `jest.config.cjs` reads both thresholds from `CLAUDE.md`, contains no literal threshold figure, and throws an error naming the metric when a threshold line is missing.
- [ ] `eslint.config.mjs` satisfies each ESLint requirement of `.claude/rules/typescript.md`: strict-type-checked and stylistic-type-checked, `parserOptions.project: true`, error-level promise and `no-unsafe-*` rules, every required plugin registered, and the `no-restricted-syntax` determinism ban at error level over `desktop/**` and `tests/desktop/**`.
- [ ] No source or test file contains `@ts-ignore`, `@ts-nocheck`, a file-level `eslint-disable`, or a suppression outside the forms authorized by `.claude/rules/typescript-suppressions.md`.
- [ ] Each production module has a mirrored test file under `tests/desktop/` that uses `jest.resetAllMocks()` in `afterEach`, uses no real timers, and creates no temporary file.
- [ ] `.github/workflows/ci.yml` contains job `typescript-checks` (name `desktop / TypeScript toolchain`, `runs-on: windows-latest`), listed in `needs:` of `full-run-marker` and `ci-required-gate`; every `uses:` line, including `actions/setup-node`, is pinned in the `@<40-hex SHA> # vX.Y.Z` form, and `Workflow lint` passes.
- [ ] `CI full run` and `CI Required Gate` succeed on the pull-request head with `typescript-checks` among their needed jobs.
- [ ] `.gitattributes` sets `eol=lf` only for the TypeScript, JSON, and configuration paths of DD17, and the branch changes no `.py` file.
- [ ] `pyproject.toml` lists `node_modules` in the Pyright `exclude` and the Black `extend-exclude`; `.gitignore` contains `/node_modules/`, `/dist/`, and `/coverage/`.
- [ ] `CLAUDE.md` `## Toolchain` and `## Trunk and CI` and `docs/developer-tooling.md` describe the TypeScript toolchain, the new check and its gate membership, and the `npm` Dependabot ecosystem, consistent with the job list of `ci.yml`.
- [ ] The pull-request body lists every added runtime and development dependency with its reason, as given in `## Dependencies`.
- [ ] No harness-managed file (`AGENTS.md`, `.claude/rules/`, `.claude/skills/`, keys of `.push-down-manifest.json`) and none of `merge_tab.py`, `convert_tab.py`, `app.py`, or `scaling.py` is modified on the branch.

## Risks

- TypeScript 7 or ESLint 10 major upgrades break peer ranges; mitigated by DD20 `ignore` entries, which must be lifted by a deliberate later change once the plugin ecosystem supports them.
- `eslint-plugin-office-addins` brings transitive dependencies (`eslint-plugin-react-native`, `eslint-plugin-prettier`, `eslint-config-prettier`) and constrains TypeScript to 5.x; accepted to satisfy `typescript.md` (DD8).
- CRLF checkout on Windows fails `prettier --check` if `.gitattributes` misses a path; mitigated by DD17 and proven only by the CI run.
- `npm ci` fails on lockfile drift; the lockfile is regenerated with `npm install` and committed in the same change.
- The `actions/setup-node` SHA and final npm versions are resolved at execution time and need network access.
- The dev container has no Node; TypeScript stages run on the host and in CI only.
