# Final QC — TypeScript static (P5-T3)

Timestamp: 2026-12-05T23-00
Command: npm run format:check; npm run lint; npm run typecheck; npm run lint:arch; npm run build:renderer
EXIT_CODE: 0
Output Summary: Every step exited 0 with 0 findings. Prettier `All matched files use Prettier code style!`; ESLint no output beyond the script banner (0 problems); tsc no diagnostics; dependency-cruiser `no dependency violations found (80 modules, 242 dependencies cruised)`; Vite renderer build completed (`built in 93ms`). No file rewritten.

| Step | Command | Exit code | Findings |
|---|---|---|---|
| Format | `npm run format:check` | 0 | 0 |
| Lint | `npm run lint` | 0 | 0 |
| Type check | `npm run typecheck` | 0 | 0 |
| Architecture boundaries | `npm run lint:arch` | 0 | 0 violations (80 modules, 242 dependencies) |
| Build | `npm run build:renderer` | 0 | 0 (renderer bundle written to the ignored build output folder) |
