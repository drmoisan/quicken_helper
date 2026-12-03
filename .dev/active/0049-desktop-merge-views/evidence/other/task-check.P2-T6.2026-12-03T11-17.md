# Task Check P2-T6 (Issue #49)

Timestamp: 2026-12-03T11-17
Command: sh SCRATCH/issue-49-taskcheck.sh tests/desktop/renderer/merge/mergeSourceScan.test.ts; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/merge/mergeSourceScan.test.ts
EXIT_CODE: 0
Output Summary: format 0, lint 0, type check 0; 1 suite, 4 tests passed.

- Changed files: tests/desktop/renderer/merge/mergeSourceScan.test.ts (new). No production file changed.
- Selection rule: the new test file.
- Tests:
  - `contains no window reference`: also asserts that the scan read all 11 sources.
  - `contains no indexOf or findIndex call`
  - `imports nothing from electron or a Node built-in`: the built-in names come from `node:module` `builtinModules`, with and without the `node:` prefix.
  - `scanner reports each forbidden token in an in-memory sample`: the negative control. It reports `window`, `indexOf(`, `findIndex(`, and the imports `electron`, `fs`, `node:path`, `electron/renderer`, and `os`. It does not report `react`.
- Suppressions: two single-line `security/detect-non-literal-fs-filename` disables, each with a specific `--` reason. They follow the pre-authorized pattern of `.claude/rules/typescript-suppressions.md`, and the precedent in `tests/desktop/contracts/renderer-build-base.contract.test.ts`. Both disables cover reads of committed sources under `desktop/renderer/merge/`, resolved from the test file's own path.
