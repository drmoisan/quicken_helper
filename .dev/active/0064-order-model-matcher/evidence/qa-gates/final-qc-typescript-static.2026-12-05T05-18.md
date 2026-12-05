# Final QC — TypeScript Static (restart pass)

Timestamp: 2026-12-05T05-18
Command: sh SCRATCH/issue-64-static-r1.sh (TypeScript steps below)
EXIT_CODE: 0
Output Summary: format:check `All matched files use Prettier code style!`; lint 0 findings; typecheck 0 errors; lint:arch `no dependency violations found (61 modules, 172 dependencies cruised)`. Zero findings. Restart reason: the [P6-T4] file-size split recorded in `evidence/other/final-qa-restart.2026-12-05T05-18.md`.

| Step | Command | EXIT_CODE | Findings |
|---|---|---|---|
| Format | `npm run format:check` | 0 | 0 |
| Lint | `npm run lint` | 0 | 0 |
| Type check | `npm run typecheck` | 0 | 0 |
| Architecture | `npm run lint:arch` | 0 | 0 violations |

No step rewrote a file.
