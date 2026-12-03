# final-qc-typescript-static

Timestamp: 2026-12-03T16-05
Command: npm run format:check; npm run lint; npm run typecheck; npm run lint:arch
EXIT_CODE: 0
Output Summary: format:check exit 0, 0 findings (All matched files use Prettier code style!); lint exit 0, 0 findings; typecheck exit 0, 0 errors; lint:arch exit 0, 0 violations (57 modules, 157 dependencies).

## Output (fts-tsformat, last 6 lines, sanitized)

```text

> quicken-helper-desktop@0.0.0 format:check
> prettier --check desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts package.json tsconfig.json .prettierrc.json

Checking formatting...
All matched files use Prettier code style!
```


> quicken-helper-desktop@0.0.0 lint
> eslint desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts



> quicken-helper-desktop@0.0.0 typecheck
> tsc --noEmit



> quicken-helper-desktop@0.0.0 lint:arch
> depcruise --config .dependency-cruiser.cjs desktop


✔ no dependency violations found (57 modules, 157 dependencies cruised)
