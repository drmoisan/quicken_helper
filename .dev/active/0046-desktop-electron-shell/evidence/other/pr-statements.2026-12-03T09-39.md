# PR Statements

Timestamp: 2026-12-03T09-39
Source: spec `## Dependencies (for the PR body)`; `evidence/qa-gates/dependency-check.2026-12-03T08-54.md`

## Dependencies added (all development dependencies in the root `package.json`)

- `electron` `^45.6.0` (owner-authorized): the desktop shell runtime and its type declarations for the main process and preload (D7, D8). No test launches Electron; the main and preload entry tests mock the module.
- `ajv` `^8.20.0` (owner-authorized): validates the v1 example messages and typed fixtures against the draft 2020-12 schemas in contract tests (D2).
- `@types/node` `^24.19.4`: the Node type declarations that the main-process modules (`node:path`, `node:child_process`, `node:fs`, `node:url`) and the contract tests require; recorded in the [P1-T1] dependency check.

## Dependencies not added

- `ajv-formats`: not added. The merged v1 schemas under `contracts/sidecar-protocol/v1/` use no `format` keyword (verified in [P1-T1]), so the conditional dependency does not apply.

## Other statements for the PR body

- `package.json` `main` is `dist/desktop/main.cjs`; scripts `build:desktop` and `desktop:start` are added. `desktop:start` was not executed (D10).
- No Python, `pyproject.toml`, or `poetry.lock` change; the Tk modules are not edited.
- Deviations from the plan are recorded in `evidence/other/deviation-*.md` (Ajv strict options, ports clock re-export, lifecycle split, preload shape checks, per-file threshold values).
