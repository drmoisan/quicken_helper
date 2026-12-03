# Preflight Fixes

Timestamp: 2026-12-03T13-44
Plan: .dev/active/0058-post-epic-cleanup/plan.2026-12-03T08-17.md
Command: mcp__drm-copilot__validate_orchestration_artifacts (artifact_type plan), before and after the fixes
EXIT_CODE: 0
Output Summary: Five trivial defects fixed in task text; no task added, removed, or reordered; validator ok before and after.

## Fixes

1. `### Test Selections` (TypeScript rule): the rule named only test files that import a changed module. `tests/desktop/renderer/merge/mergeSourceScan.test.ts` reads `desktop/renderer/merge/rowFormat.ts` by literal path without importing it, so the rule now reads "imports or names a changed module or file" and names that test, as `## Test Cadence (Mandatory)` requires.
2. [P2-T4] acceptance: a selection Jest run with `--coverage` applies the `jest.config.cjs` glob threshold to every `desktop/` file the selection does not exercise and exits non-zero. The coverage observation now names `--coverage --collectCoverageFrom=desktop/renderer/merge/rowFormat.ts`; the asserted 100% figures are unchanged.
3. [P2-T5]: the new renderer test file needs the `@jest-environment jsdom` docblock that `jest.config.cjs` requires for renderer tests (default environment `node`); the setup list now names it.
4. [P4-T1] acceptance: the two `git grep -F` searches had no pathspec and also match `.dev/` documents that quote the wording; both now carry `-- .github/workflows/ci.yml docs/developer-tooling.md`. The asserted tokens are unchanged.
5. [P4-T4] add branch: `docs/developer-tooling.md` states "It produces seven checks" above the `### CI jobs` table. The task now also changes that to "eight checks" and places the new row directly before the `CI full run` row so that "six jobs above" stays accurate.
