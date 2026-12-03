# Preflight Fixes — issue #45 desktop-frontend-toolchain

Timestamp: 2026-12-03T06-31
Plan: .dev/active/0045-desktop-frontend-toolchain/plan.2026-12-03T01-04.md
Command: single-pass preflight review (no toolchain command run); validator `mcp__drm-copilot__validate_orchestration_artifacts` with `artifact_type: plan`
EXIT_CODE: 0
Output Summary: five trivial defects fixed in task text; no task added, removed, or reordered; installed MCP validator returned ok after the fixes. Substantive defects are returned in the preflight signal, not here.

## Fixes

1. `## Execution Terms`, task-check bullet — task-ordering literal (validator-blind). ESLint 9 exits 2 when no `eslint.config.mjs` exists, so the task checks of [P1-T2] and [P1-T3] could not pass. ESLint on JSON files also finds no matching configuration. Change: ESLint runs on the changed TypeScript and JavaScript files only, and only once `eslint.config.mjs` exists (from [P1-T4]); Prettier still checks JSON. This follows the existing "`npm run typecheck` once `tsconfig.json` exists" pattern.
2. [P0-T1] — unsatisfiable search scope (validator-blind). After the worktree `poetry install`, the Glob `**/*.{ts,tsx,js,cjs,mjs}` outside `node_modules` lists untracked `.js` files under `.venv` (pyright, coverage, viztracer, pip packages), so "lists zero files" could not pass. Change: a `git ls-files` listing of the same extensions over tracked files. The meaning (no TypeScript or JavaScript source in the repository) is unchanged.
3. [P1-T3] — literal file set. Prettier infers no parser for `.gitattributes` and `.prettierignore`, so a check "over the new files" exits non-zero. Change: name `tsconfig.json`, `vite.config.ts`, and `.prettierrc.json`.
4. [P2-T2] — missing literal that a later acceptance condition requires. [P3-T3] requires one `afterEach` with `jest.resetAllMocks()` in each of the four test files (spec `## Testing Strategy`, AC-11), but the `main.test.tsx` description omitted it. Change: the description states the `afterEach` reset, which also removes the root element.
5. [P3-T3] and `## Pre-Mortem` `File size` — unsatisfiable literal. The generated `package-lock.json` is a new file of several thousand lines, so "every file is below 500 lines" could not pass. The file-size policy covers production, test, and script files. Change: the generated lockfile is excluded from the line-count acceptance.
