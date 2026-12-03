# Boundary Violation Proof (DD16)

Timestamp: 2026-12-03T07-52
Command: npm run arch:violation-fixture ; sh SCRATCH/issue-45-violation-step.sh
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: `npm run arch:violation-fixture` exits 1 and its output names `renderer-no-node-builtins` (1 dependency violation, 1 error). The CI step body in `SCRATCH/issue-45-violation-step.sh` exits 0 (expected rejection observed). With the fixture present, `npm run lint:arch` reports no dependency violations (6 modules), and `npm run typecheck`, `npm run lint`, and `npm run format:check` exit 0.

- Task: [P2-T3]
- Fixture: `tests/desktop/architecture/fixtures/boundary-violation/desktop/renderer/imports-node-builtin.ts` (imports `existsSync` from `node:fs` and exports it as `fileCheck`).

## depcruise output (host root replaced by `<root>`)

```text
> quicken-helper-desktop@0.0.0 arch:violation-fixture
> depcruise --config .dependency-cruiser.cjs --output-type err tests/desktop/architecture/fixtures/boundary-violation

  error renderer-no-node-builtins: tests/desktop/architecture/fixtures/boundary-violation/desktop/renderer/imports-node-builtin.ts → fs

x 1 dependency violations (1 errors, 0 warnings). 2 modules, 1 dependencies cruised.
```

## Results

| Command | Exit code | Observation |
|---|---|---|
| `npm run arch:violation-fixture` | 1 | output contains `renderer-no-node-builtins` |
| `sh SCRATCH/issue-45-violation-step.sh` (CI step body) | 0 | prints the rejection message and ends with `exit 0` |
| `npm run lint:arch` | 0 | no dependency violations found (6 modules, 5 dependencies cruised) |
| `npm run typecheck` | 0 | fixture excluded by `tsconfig.json` |
| `npm run lint` | 0 | fixture excluded by ESLint `ignores` |
| `npm run format:check` | 0 | fixture excluded by `.prettierignore`; All matched files use Prettier code style! |

## CI step body

The script holds the body of the [P2-T4] step: it suspends errexit (`set +e`), captures the output and exit status of `npm run arch:violation-fixture`, restores errexit, fails when the status is 0 or the output lacks `renderer-no-node-builtins`, and ends its success path with `exit 0`.
