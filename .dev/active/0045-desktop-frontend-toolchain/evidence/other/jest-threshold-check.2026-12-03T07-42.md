# Jest Threshold Check

Timestamp: 2026-12-03T07-42
Command: node SCRATCH/issue-45-threshold-check.cjs ; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --showConfig ; sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/shared/absent.test.ts
EXIT_CODE: 0
Output Summary: Threshold check RESULT PASS: removing the Line line throws an error naming `Line`; removing the Branch line throws an error naming `Branch`; the unpatched configuration has one `coverageThreshold` key `./desktop/**/*.{ts,tsx}` with `lines` 85 and `branches` 75, equal to `CLAUDE.md`. A Grep of `jest.config.cjs` for `85`, `75`, and `global` has no match. Launcher `jest --showConfig` exit 0 with `coverageDirectory` ending in `artifacts\typescript\coverage`. Launcher `jest tests/desktop/shared/absent.test.ts` exit 1 (No tests found), showing the shim propagates failure.

- Task: [P1-T5]
- `SCRATCH/issue-45-threshold-check.cjs` replaces `fs.readFileSync` of the `node:fs` module object in memory to serve `CLAUDE.md` text with one threshold line removed, requires `jest.config.cjs` afresh each time (cache cleared), then requires it unpatched. No file is written.

## Threshold check output

```text
CASE missing Line: error="CLAUDE.md "## Coverage Thresholds" has no "- Line coverage >= NN%" line." names-metric=true
CASE missing Branch: error="CLAUDE.md "## Coverage Thresholds" has no "- Branch coverage >= NN%" line." names-metric=true
CASE unpatched: keys=["./desktop/**/*.{ts,tsx}"] lines=85 branches=75 CLAUDE.md line=85 branch=75
RESULT PASS
```

## Literal Grep

- Command: `grep -nE "85|75|global" jest.config.cjs`; exit 1 (no match).

## Launcher checks

| Command | Exit code | Observation |
|---|---|---|
| `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --showConfig` | 0 | `"coverageDirectory": "<root>\\artifacts\\typescript\\coverage"` (host root replaced by `<root>`; Jest prints the Windows separator) |
| `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/shared/absent.test.ts` | 1 | `No tests found, exiting with code 1` |

## Implementation note

The first draft built the pattern with `new RegExp` from a template, and a second draft used the CI pattern literally. `eslint-plugin-security` reported `detect-non-literal-regexp`, then `detect-unsafe-regex` (nested quantifier) and `detect-object-injection` as warnings. The final form captures `([\d.]+)` and validates the figure (finite number, no leading or trailing dot), which accepts exactly the figures the CI pattern `^- {metric} coverage >= (\d+(?:\.\d+)?)%` accepts, and ESLint reports zero problems without a suppression.
