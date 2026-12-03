# Final QC — TypeScript Static (restart pass)

Timestamp: 2026-12-03T08-02
Command: sh SCRATCH/issue-45-final-ts.sh (npm ci ; npm run format:check ; npm run lint ; npm run typecheck ; npm run lint:arch ; sh SCRATCH/issue-45-violation-step.sh ; npm run build:renderer)
EXIT_CODE: 0
Output Summary: Every step exits 0 in one pass after the `jest.config.cjs` `roots` fix. `npm ci` installed from the lockfile; Prettier: All matched files use Prettier code style!; ESLint: 0 problems; `tsc`: 0 errors; dependency-cruiser: no dependency violations found (6 modules, 5 dependencies cruised); the violation script exits 0 after `arch:violation-fixture` exits 1 and names `renderer-no-node-builtins`; `vite build` exits 0.

- Task: [P3-T1] (loop restarted from [P3-T4])
- Pass type: full
- Tier: CURRENT
- Restart reason: [P3-T4] self-review FAIL row: `jest.config.cjs` `roots` did not include `desktop`, so an untested production file was not reported (`FEATURE/evidence/other/self-review-fix.jest-roots.2026-12-03T08-02.md`).
- Superseded artifact: `final-qc-typescript-static.2026-12-03T07-57.md` (first pass).

| Step | Command | Exit code | Finding count |
|---|---|---|---|
| Install | `npm ci` | 0 | 0 |
| Format | `npm run format:check` | 0 | 0 |
| Lint | `npm run lint` | 0 | 0 |
| Type check | `npm run typecheck` | 0 | 0 |
| Architecture boundary | `npm run lint:arch` | 0 | 0 violations |
| Boundary-violation fixture | `sh SCRATCH/issue-45-violation-step.sh` | 0 (fixture command exit 1, as expected) | 1 expected violation, `renderer-no-node-builtins` |
| Renderer build | `npm run build:renderer` | 0 | 0 |
