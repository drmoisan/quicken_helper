# final-qc-typescript-static

Timestamp: 2026-12-03T11-01
Command: npm run format:check ; lint ; typecheck ; lint:arch (steps below)

## format
Command: npm run format:check
EXIT_CODE: 0
Output Summary:
```text

> quicken-helper-desktop@0.0.0 format:check
> prettier --check desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts package.json tsconfig.json .prettierrc.json

Checking formatting...
All matched files use Prettier code style!
```

## lint
Command: npm run lint
EXIT_CODE: 0
Output Summary:
```text

> quicken-helper-desktop@0.0.0 lint
> eslint desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts

```

## typecheck
Command: npm run typecheck
EXIT_CODE: 0
Output Summary:
```text

> quicken-helper-desktop@0.0.0 typecheck
> tsc --noEmit

```

## depcruise
Command: npm run lint:arch
EXIT_CODE: 0
Output Summary:
```text
> quicken-helper-desktop@0.0.0 lint:arch
> depcruise --config .dependency-cruiser.cjs desktop


✔ no dependency violations found (45 modules, 105 dependencies cruised)

```

EXIT_CODE: 0
Output Summary: every step above exits 0; finding count 0 per step when EXIT_CODE is 0.
