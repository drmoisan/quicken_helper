# Final QC — TypeScript static (confirmation pass, integration sync)

Timestamp: 2026-12-06T00-56
Command: npm run format:check ; npm run lint ; npm run typecheck ; npm run lint:arch ; npm run build:renderer
EXIT_CODE: 0
Head: 4b341e2b78acc6230150ad71a606f770ee682088
Pass type: confirmation
Tier: CURRENT
Restart reason: none
Trigger files: none
Output Summary:
- `npm run format:check` — EXIT_CODE 0; findings 0; `All matched files use Prettier code style!`
- `npm run lint` — EXIT_CODE 0; findings 0.
- `npm run typecheck` — EXIT_CODE 0; findings 0.
- `npm run lint:arch` — EXIT_CODE 0; findings 0; `no dependency violations found (83 modules, 257 dependencies cruised)`.
- `npm run build:renderer` — EXIT_CODE 0; renderer built.
- File sizes: largest tracked source file 798 lines (`tests/utilities/test_converters_scalar.py`, not touched); `desktop/shared/protocol/v1-methods.ts` 762 lines; no file above 800 lines.
