# Scope, Suppression, and Test-Rule Check

Timestamp: 2026-12-03T08-00
Command: git merge-base origin/epic/gui-modernization-integration HEAD ; git diff --name-status 546ad3f ; git status --porcelain --untracked-files=all ; node SCRATCH/issue-45-scope.cjs ; Grep tool searches over desktop/ and tests/desktop/
EXIT_CODE: 0
Output Summary: Outside `FEATURE`, the changed paths are exactly the 28 paths of the plan's `## Execution Terms` list (6 modified, 22 added). No `.py` path, no `.push-down-manifest.json` key, none of the four Tk files, and no `AGENTS.md`, `.claude/rules/`, `.claude/skills/`, or `config/file-size-baseline.json` path changed. Suppression Grep: no match for `@ts-ignore`, `@ts-nocheck`, `eslint-disable`, or `@ts-expect-error`. Timer, clock, and temporary-file Grep of `tests/desktop/` outside the fixture folder: no match. Each of the four test files has one `afterEach` containing `jest.resetAllMocks()`. No personal name or host path in any new file. Every new file except the generated `package-lock.json` is below 500 lines (largest: `eslint.config.mjs`, 118).

- Task: [P3-T3]

## Comparison base

- Primary base: `git merge-base origin/epic/gui-modernization-integration HEAD` = `546ad3f` (the pull-request base, because this branch's pull request targets `epic/gui-modernization-integration`, not `main`). The integration-branch merge base is used per the delegation instruction.
- Supplementary: `git merge-base origin/main HEAD` (`BASE` of the plan) also lists the epic planning commits already on the integration branch (52 paths under `.dev/active/` of this and other children, 2 under `.dev/epics/`, 7 under `.dev/potential/` including the promotion pair) plus the same six modified files. Those `.dev/` paths are outside this executor's changes and are recorded as information only.

## Changed paths (base `546ad3f` plus `git status --porcelain`)

Modified (tracked): `.github/dependabot.yml`, `.github/workflows/ci.yml`, `.gitignore`, `CLAUDE.md`, `docs/developer-tooling.md`, `pyproject.toml`; and inside `FEATURE`: `plan.2026-12-03T01-04.md`, `spec.md`, `user-story.md`.

Added (untracked): `.dependency-cruiser.cjs`, `.gitattributes`, `.nvmrc`, `.prettierignore`, `.prettierrc.json`, `desktop/renderer/app.tsx`, `desktop/renderer/index.html`, `desktop/renderer/main.tsx`, `desktop/renderer/mount.tsx`, `desktop/shared/clock.ts`, `eslint.config.mjs`, `jest.config.cjs`, `package-lock.json`, `package.json`, `run-jest.cjs`, `tests/desktop/architecture/fixtures/boundary-violation/desktop/renderer/imports-node-builtin.ts`, `tests/desktop/renderer/app.test.tsx`, `tests/desktop/renderer/main.test.tsx`, `tests/desktop/renderer/mount.test.tsx`, `tests/desktop/shared/clock.test.ts`, `tsconfig.json`, `vite.config.ts`; and evidence files under `FEATURE/evidence/`.

Comparison with `## Execution Terms`: identical set (6 modified, 5 new production, 4 new tests, 1 fixture, 12 new configuration). No `.claude/agent-memory/` path and no `.dev/potential/` path changed in this execution.

## Manifest lookup

`.push-down-manifest.json` holds 706 keys; none of the 28 changed paths is a key (lookup verified against the known keys `AGENTS.md` and `.claude/rules/typescript.md`). Changed `.py` paths: none.

## Suppression Grep (`desktop/`, `tests/desktop/`)

| Token | Matches |
|---|---|
| `@ts-ignore` | none |
| `@ts-nocheck` | none |
| `eslint-disable` | none |
| `@ts-expect-error` | none |

## Test-rule Greps (`tests/desktop/`, fixture folder excluded)

| Token | Matches outside the fixture folder |
|---|---|
| `setTimeout`, `setInterval`, `Date.now`, `Math.random`, `useRealTimers` | none |
| `tmpdir`, `mkdtemp`, `writeFile` | none |
| `node:fs` | none (the only match is the fixture `imports-node-builtin.ts`, which is excluded by design) |

| Test file | `afterEach` blocks | Blocks containing `jest.resetAllMocks()` |
|---|---|---|
| `tests/desktop/shared/clock.test.ts` | 1 | 1 |
| `tests/desktop/renderer/app.test.tsx` | 1 | 1 |
| `tests/desktop/renderer/mount.test.tsx` | 1 | 1 |
| `tests/desktop/renderer/main.test.tsx` | 1 | 1 |

## Personal-name and host-path Grep (all 22 new files)

Tokens `Users`, the owner's surname and account name (and their short-path form): no match in any new file.

## Logical line counts (new files)

| File | Lines |
|---|---|
| `.dependency-cruiser.cjs` | 95 |
| `.gitattributes` | 13 |
| `.nvmrc` | 1 |
| `.prettierignore` | 5 |
| `.prettierrc.json` | 3 |
| `desktop/renderer/app.tsx` | 21 |
| `desktop/renderer/index.html` | 12 |
| `desktop/renderer/main.tsx` | 4 |
| `desktop/renderer/mount.tsx` | 27 |
| `desktop/shared/clock.ts` | 27 |
| `eslint.config.mjs` | 118 |
| `jest.config.cjs` | 85 |
| `package-lock.json` | 10691 (generated; outside the file-size policy) |
| `package.json` | 48 |
| `run-jest.cjs` | 11 |
| `tests/desktop/architecture/fixtures/boundary-violation/desktop/renderer/imports-node-builtin.ts` | 6 |
| `tests/desktop/renderer/app.test.tsx` | 34 |
| `tests/desktop/renderer/main.test.tsx` | 31 |
| `tests/desktop/renderer/mount.test.tsx` | 55 |
| `tests/desktop/shared/clock.test.ts` | 64 |
| `tsconfig.json` | 21 |
| `vite.config.ts` | 12 |
