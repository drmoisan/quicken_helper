# `0045-desktop-frontend-toolchain` — User Story

- Issue: #45
- Epic: gui-modernization (issue #44), wave 0
- Owner: repository owner
- Status: Approved for planning
- Last Updated: 2026-12-03
- Spec: `.dev/active/0045-desktop-frontend-toolchain/spec.md`

## Story Statement

- As a developer of the desktop front end, I want a root TypeScript workspace with formatting, linting, type checking, architecture-boundary checks, and Jest coverage already configured over working code, so that the Electron shell and React views can be added without first building or debating the toolchain.
- As the repository owner, I want the TypeScript toolchain to run as a required CI job on Windows, with coverage thresholds read from `CLAUDE.md`, so that no TypeScript change merges into `main` without passing the same quality bar as the Python code.
- As a maintainer, I want npm dependencies covered by the existing grouped Dependabot update and the Python toolchain isolated from `node_modules`, so that the new ecosystem adds no unattended drift and no regression to the Python jobs.

## Problem / Why

The repository has no TypeScript workspace, toolchain, or CI job, so the React front end and the Electron shell have nowhere to land and no quality gate.

## Personas & Scenarios

- Persona: front-end developer (human or agent) delivering later epic children.
  - Works in `desktop/` under the layer rules of epic decision D6.
  - Needs deterministic, fast local checks that match CI exactly.
  - Is held to the `.claude/rules/typescript.md` lint, suppression, and determinism rules and to per-file coverage.
- Persona: repository owner reviewing pull requests.
  - Relies on `CI Required Gate` as the single merge signal.
  - Needs every added dependency stated with its reason in the pull-request body.
- Scenario: adding a renderer component in a later child.
  - The developer adds `desktop/renderer/<component>.tsx` and its test under `tests/desktop/renderer/`.
  - Locally, the developer runs `npm run format:check`, `npm run lint`, `npm run typecheck`, `npm run lint:arch`, and the Jest launcher with coverage.
  - If the component imports a Node built-in, `lint:arch` reports `renderer-no-node-builtins` and the check fails.
  - If the component falls below the `CLAUDE.md` line or branch threshold, Jest fails for that file.
  - The pull request runs `desktop / TypeScript toolchain` on `windows-latest`; `CI Required Gate` succeeds only when that job and the existing Python jobs succeed.

## Acceptance Criteria

- [ ] `npm ci`, `npm run format:check`, `npm run lint`, `npm run typecheck`, `npm run lint:arch`, and Jest with coverage (local launcher `run-test-suite.sh jest --coverage`; CI `npm run test:unit:coverage`) each exit 0 locally, with evidence under `evidence/qa-gates/`, and in the `desktop / TypeScript toolchain` job on the pull-request head.
- [ ] `npm run build:renderer` exits 0 locally and in the `desktop / TypeScript toolchain` job.
- [x] A deliberate boundary violation is rejected: `npm run arch:violation-fixture` over the committed renderer fixture importing `node:fs` exits non-zero and its output names `renderer-no-node-builtins`; the CI step fails when either condition is not met; the local output is recorded under `evidence/other/`.
- [x] `.dependency-cruiser.cjs` defines the renderer, preload, main, and shared rules of D6 plus `no-circular` and `not-to-unresolvable`, and `npm run lint:arch` over `desktop/` reports zero violations.
- [ ] `.github/dependabot.yml` lists the `npm` ecosystem at `/` in the `all-dependencies` group, with `ignore` entries for semver-major updates of `typescript` and `eslint`, and passes the `Validate dependabot.yml` step of `Workflow lint`.
- [ ] Existing Python CI jobs (`Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`) pass on the pull-request head, and local Black, Ruff, Pyright, and pytest-with-coverage results match the Phase 0 baseline.
- [x] Every TypeScript production file under `desktop/` meets the line and branch thresholds stated in `CLAUDE.md` `## Coverage Thresholds`, enforced per file by `jest.config.cjs`; no production file is excluded from `collectCoverageFrom`.
- [x] `jest.config.cjs` reads both thresholds from `CLAUDE.md`, contains no literal threshold figure, and throws an error naming the metric when a threshold line is missing.
- [x] `eslint.config.mjs` satisfies each ESLint requirement of `.claude/rules/typescript.md`: strict-type-checked and stylistic-type-checked, `parserOptions.project: true`, error-level promise and `no-unsafe-*` rules, every required plugin registered, and the `no-restricted-syntax` determinism ban at error level over `desktop/**` and `tests/desktop/**`.
- [x] No source or test file contains `@ts-ignore`, `@ts-nocheck`, a file-level `eslint-disable`, or a suppression outside the forms authorized by `.claude/rules/typescript-suppressions.md`.
- [x] Each production module has a mirrored test file under `tests/desktop/` that uses `jest.resetAllMocks()` in `afterEach`, uses no real timers, and creates no temporary file.
- [ ] `.github/workflows/ci.yml` contains job `typescript-checks` (name `desktop / TypeScript toolchain`, `runs-on: windows-latest`), listed in `needs:` of `full-run-marker` and `ci-required-gate`; every `uses:` line, including `actions/setup-node`, is pinned in the `@<40-hex SHA> # vX.Y.Z` form, and `Workflow lint` passes.
- [ ] `CI full run` and `CI Required Gate` succeed on the pull-request head with `typescript-checks` among their needed jobs.
- [x] `.gitattributes` sets `eol=lf` only for the TypeScript, JSON, and configuration paths of spec DD17, and the branch changes no `.py` file.
- [x] `pyproject.toml` lists `node_modules` in the Pyright `exclude` and the Black `extend-exclude`; `.gitignore` contains `/node_modules/`, `/dist/`, and `/coverage/`.
- [x] `CLAUDE.md` `## Toolchain` and `## Trunk and CI` and `docs/developer-tooling.md` describe the TypeScript toolchain, the new check and its gate membership, and the `npm` Dependabot ecosystem, consistent with the job list of `ci.yml`.
- [ ] The pull-request body lists every added runtime and development dependency with its reason, as given in spec `## Dependencies`.
- [x] No harness-managed file (`AGENTS.md`, `.claude/rules/`, `.claude/skills/`, keys of `.push-down-manifest.json`) and none of `merge_tab.py`, `convert_tab.py`, `app.py`, or `scaling.py` is modified on the branch.

## Non-Goals

- Electron main-process or preload code, and the Electron dependency (desktop-electron-shell).
- Sidecar protocol types, JSON Schema contracts, and `ajv` (later children, per epic decisions D2 and D3).
- Changes to the Tk user interface modules.
- Node in the dev container image, packaging, and repository-wide line-ending renormalization.
- Edits to harness-managed files.
