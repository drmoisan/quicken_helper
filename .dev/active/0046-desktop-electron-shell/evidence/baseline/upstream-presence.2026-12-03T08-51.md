# Upstream Presence (P0-T1)

Timestamp: 2026-12-03T08-51
Command: git merge-base origin/epic/gui-modernization-integration HEAD; git log --merges --oneline -6 origin/epic/gui-modernization-integration; git ls-files <upstream paths>; Grep "format" contracts/sidecar-protocol/v1; npm view electron version; npm view electron dependencies; npm ls @types/node; Grep tests/ for configuration file names
EXIT_CODE: 0
Output Summary: Both upstream merges are present (PR #51 desktop-frontend-toolchain, PR #52 desktop-python-sidecar). Every path of `## Upstream Dependency` is tracked on HEAD. No schema uses the `format` keyword, so `ajv-formats` is not added. Current stable electron is 45.6.0 and depends on `@types/node` `^24.9.0`. No existing test reads a configuration file named by the plan.

## Environment preparation

- `node_modules` was absent in this worktree; `npm ci` was run at the repository root (exit 0, 651 packages added).

## BASE and merges

- BASE: the merge base of `origin/epic/gui-modernization-integration` and `HEAD` (equal to the integration tip at execution start).
- `git log --merges` lists:
  - `Merge pull request #52 from drmoisan/feature/desktop-python-sidecar-47`
  - `Merge pull request #51 from drmoisan/feature/desktop-frontend-toolchain-45`

## Tracked upstream paths (`git ls-files`)

- `package.json`, `package-lock.json`, `run-jest.cjs`, `jest.config.cjs`, `eslint.config.mjs`, `.prettierrc.json`, `.dependency-cruiser.cjs`, `vite.config.ts`, `.github/workflows/ci.yml` (job `typescript-checks`, name `desktop / TypeScript toolchain`).
- `desktop/shared/clock.ts`; `desktop/renderer/app.tsx`, `index.html`, `main.tsx`, `mount.tsx`.
- `contracts/sidecar-protocol/v1/`: `methods/` (16 schemas), `notifications/` (`task.finished`, `task.progress`), `errors.schema.json`, `common.schema.json`, `envelope.schema.json`, `examples/` (57 files).
- `quicken_helper/sidecar/` (`__main__.py` provides `python -m quicken_helper.sidecar`).

## Names read by later tasks (UPSTREAM)

| Item | Recorded name |
|---|---|
| Jest configuration | `jest.config.cjs` |
| ESLint configuration | `eslint.config.mjs` (determinism allowlist constant `determinismInfrastructureAllowlist`) |
| Prettier configuration | `.prettierrc.json` (with `.prettierignore`) |
| Vite renderer configuration | `vite.config.ts` (root `desktop/renderer`, output `dist/renderer`) |
| Renderer root component | `desktop/renderer/app.tsx` (`App`); mounted by `desktop/renderer/mount.tsx` (`mountApp`) |
| Root component mirrored test | `tests/desktop/renderer/app.test.tsx` |
| Coverage report path | `artifacts/typescript/coverage/coverage-summary.json` (`coverageDirectory` `artifacts/typescript/coverage`, reporters `text`, `json-summary`, `lcov`) |
| Format-check script | `npm run format:check` |
| Lint script | `npm run lint` |
| Type-check script | `npm run typecheck` |
| Boundary script | `npm run lint:arch` |
| Coverage script | `npm run test:unit:coverage` (launcher form: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage`) |
| Renderer build script | `npm run build:renderer` |

## Existing `desktop/shared/` files and exports

- `desktop/shared/clock.ts`: `Clock` (interface, `now(): Date`), `elapsedMilliseconds`. Mirrored test `tests/desktop/shared/clock.test.ts`.
- No `desktop/shared/protocol/` or `desktop/shared/ipc/` file exists; [P1-T2] creates them.

## Tests that read configuration files

- Grep of `tests/` for `package.json`, `dependency-cruiser`, `jest.config`, `eslint.config`, `index.html`, `vite.config`, `run-jest`, `prettierrc`: no files found. No existing test asserts a configuration file's content, so no existing test is updated by the configuration edits.

## Launcher `jest` suite entry

- Built-in suite `jest` runs `node run-jest.cjs` in the repository root. `config/test-execution-policy.json` is absent, so the built-in defaults apply.

## Schema `format` keyword

- Grep of `contracts/sidecar-protocol/v1` for `"format"`: 0 matches. `ajv-formats` is not added (spec decision 9).

## Electron

- `npm view electron version`: `45.6.0` (stable major 45).
- `npm view electron dependencies`: `@types/node` `^24.9.0`, `@electron/get` `^5.0.0`, `@electron-internal/extract-zip` `^1.0.1`.
- `npm view electron@45.6.0 scripts`: none (no install-time binary download).
- `npm ls @types/node` before the change: one version, 26.6.11 (transitive).

## Observations relevant to later tasks

- `jest.config.cjs` already holds a glob threshold key `./desktop/**/*.{ts,tsx}` whose figures are read from `CLAUDE.md`; see `evidence/other/deviation-jest-thresholds.*.md`.
- `.gitignore` already contains `/dist/` and `dist/`.
- `.dependency-cruiser.cjs` sets `tsPreCompilationDeps: true`.
