# Final QC - TypeScript static

Timestamp: 2026-12-05T00-31
Command: npm run format:check ; npm run lint ; npm run typecheck ; npm run lint:arch (through SCRATCH/issue-67-static.sh) ; npm run build:renderer
EXIT_CODE: 0
Head: 1ece43763f86ff8d967581a1548ff689cab6291b
Output Summary:
- npm run format:check: exit 0, findings 0 (All matched files use Prettier code style!).
- npm run lint: exit 0, findings 0 (no ESLint output).
- npm run typecheck: exit 0, findings 0 (no tsc output).
- npm run lint:arch: exit 0, findings 0 (no dependency violations found, 65 modules, 185 dependencies cruised).
- npm run build:renderer: exit 0 (vite build, 49 modules transformed, dist/renderer written; the Vite native config-loader notice is informational).
- No step rewrote a tracked file; `git status --porcelain` was empty after the steps. format:check, lint, typecheck, and lint:arch ran at the Head commit; build:renderer ran at 7ddbe84, which differs from the Head commit only in feature-folder evidence and the plan file.
