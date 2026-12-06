# Final QC: TypeScript static steps (P6-T2)

Timestamp: 2026-12-05T23-47
Command: npm run format:check ; npm run lint ; npm run typecheck ; npm run lint:arch ; npm run build:renderer
EXIT_CODE: 0
Head: 87c168720380a163435b4ec2fc5fa786798802ff
Output Summary: all five steps exited 0 with zero findings on a clean tree. No step rewrote a tracked file (`format:check` is the check-only script; `dist/` is ignored).

## Steps

| Step | Command | Exit code | Finding count | Output |
|---|---|---|---|---|
| Format | `npm run format:check` | 0 | 0 | `All matched files use Prettier code style!` |
| Lint | `npm run lint` | 0 | 0 | ESLint printed no finding |
| Type check | `npm run typecheck` | 0 | 0 | `tsc --noEmit` printed no error |
| Architecture | `npm run lint:arch` | 0 | 0 | `no dependency violations found (88 modules, 257 dependencies cruised)` |
| Build | `npm run build:renderer` | 0 | 0 | `built` |

## Loop history

- Pass 1 measured head `97429315c687196451bbff2158ed4e6f6d22a407` with the same results. The loop restarted after the P6-T6 fix in commit `87c168720380a163435b4ec2fc5fa786798802ff` (see `final-qc-python-static.<timestamp>.md`).
- Pass 2 (this artifact) measured head `87c168720380a163435b4ec2fc5fa786798802ff`.
