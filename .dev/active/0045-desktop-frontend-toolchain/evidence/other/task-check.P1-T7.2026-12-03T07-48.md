# Task Check [P1-T7]

Timestamp: 2026-12-03T07-48
Command: sh SCRATCH/issue-45-taskcheck.sh "desktop/shared/clock.ts tests/desktop/shared/clock.test.ts" "desktop/shared/clock.ts tests/desktop/shared/clock.test.ts" yes "tests/desktop/shared/clock.test.ts" ; npm run lint:arch ; sh SCRATCH/issue-45-probes.sh
EXIT_CODE: 0
Output Summary: Prettier --check All matched files use Prettier code style! (exit 0); ESLint exit 0; `npm run typecheck` exit 0; launcher Jest selection `tests/desktop/shared/clock.test.ts`: 1 suite, 4 tests passed, exit 0. `npm run lint:arch`: no dependency violations found (1 module), exit 0. All seven determinism probes exit 1 and report `no-restricted-syntax`; the control sample exits 0.

- Changed files: `desktop/shared/clock.ts` (new), `tests/desktop/shared/clock.test.ts` (new).
- Selection: `tests/desktop/shared/clock.test.ts`. Rule: the mirrored test file of the changed production file plus every test file under `tests/desktop/` that imports it (only this file imports it).
- Jest command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/shared/clock.test.ts` (no `--coverage`).
- Tests passed: `returns elapsed milliseconds`, `returns zero when start equals now`, `throws RangeError when start is later than now`, `reads the injected clock once`.

| Step | Command | Exit code | Findings |
|---|---|---|---|
| Format | `npx prettier --check desktop/shared/clock.ts tests/desktop/shared/clock.test.ts` | 0 | 0 |
| Lint | `npx eslint desktop/shared/clock.ts tests/desktop/shared/clock.test.ts` | 0 | 0 |
| Type check | `npm run typecheck` | 0 | 0 |
| Jest selection | launcher `jest tests/desktop/shared/clock.test.ts` | 0 | 4 passed, 0 failed |
| Architecture | `npm run lint:arch` | 0 | 0 violations |

## Determinism probes (DD9)

Each probe is a separate ESLint run that reads one sample on stdin: `node node_modules/eslint/bin/eslint.js --stdin --stdin-filename <file> --parser-options project:false --parser-options projectService:true`.

| Sample | `--stdin-filename` | Exit code | Reported rule IDs |
|---|---|---|---|
| `Date.now();` | `desktop/shared/clock.ts` | 1 | `no-restricted-syntax` |
| `Math.random();` | `desktop/shared/clock.ts` | 1 | `no-restricted-syntax` |
| `setTimeout(() => undefined, 0);` | `desktop/shared/clock.ts` | 1 | `no-restricted-syntax` |
| `setInterval(() => undefined, 0);` | `desktop/shared/clock.ts` | 1 | `no-restricted-syntax` |
| `window.setTimeout(() => undefined, 0);` | `desktop/shared/clock.ts` | 1 | `no-restricted-syntax` |
| `globalThis.setInterval(() => undefined, 0);` | `desktop/shared/clock.ts` | 1 | `no-restricted-syntax` |
| `Date.now();` | `tests/desktop/shared/clock.test.ts` | 1 | `no-restricted-syntax` |
| control: `export const probeValue = 1;` | `desktop/shared/clock.ts` | 0 | none |

### Probe procedure note (recorded deviation in command form)

The first probe run used `npx eslint --stdin --stdin-filename <file>` with the repository configuration unchanged. Every probe exited 0 (or 2 with `--format unix`, a formatter that ESLint 9 no longer ships). Diagnosis: with `parserOptions.project: true`, typescript-eslint parsed the on-disk `desktop/shared/clock.ts` instead of the stdin text. A stdin sample `const a: any = 1; Date.now();` was also not reported, while stdin text for a file outside the TypeScript project (`probe.mjs`) was linted normally. The selectors were not at fault, so [P1-T4] was not changed. The probes therefore override the parser mode on the probe command line only (`project:false`, `projectService:true`), which opens the file with the supplied stdin text. The `no-restricted-syntax` rule, its selectors, and its `files` scope come from `eslint.config.mjs` unchanged. The control row shows that a sample with no banned API reports nothing.
