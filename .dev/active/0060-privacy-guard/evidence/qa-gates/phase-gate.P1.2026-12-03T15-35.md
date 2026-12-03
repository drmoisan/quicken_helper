# phase-gate.P1

Timestamp: 2026-12-03T15-35
Command: sh SCRATCH/issue-60-phasegate.sh (black --check ., ruff check --no-fix, pyright, npm run format:check, npm run lint, npm run typecheck, npm run lint:arch, then the launcher unit stage over the union)
EXIT_CODE: 0
Output Summary: Phase 1 gate, one clean pass. Black: would be left unchanged; Ruff: All checks passed!; Pyright: 0 errors; format:check, lint, typecheck, lint:arch: exit 0.
Union and rule: the Phase 1 tasks changed only Markdown, JSON records, and .gitignore; a Grep of tests/ finds no reader (### Test Selections), so the union is empty for both languages.
Unit stage: no selected tests (pytest and Jest).

## Output (g1-black, last 2 lines, sanitized)

```text
All done! \u2728 \U0001f370 \u2728
180 files would be left unchanged.
```

## Output (g1-ruff, last 1 lines, sanitized)

```text
All checks passed!
```

## Output (g1-pyright, last 3 lines, sanitized)

```text
0 errors, 0 warnings, 0 informations
WARNING: there is a new pyright version available (v1.1.407 -> v1.1.414).
Please install the new version or set PYRIGHT_PYTHON_FORCE_VERSION to `latest`
```

## Output (g1-tsformat, last 4 lines, sanitized)

```text
> prettier --check desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts package.json tsconfig.json .prettierrc.json

Checking formatting...
All matched files use Prettier code style!
```

## Output (g1-tslint, last 3 lines, sanitized)

```text

> quicken-helper-desktop@0.0.0 lint
> eslint desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts
```

## Output (g1-tstypecheck, last 3 lines, sanitized)

```text

> quicken-helper-desktop@0.0.0 typecheck
> tsc --noEmit
```

## Output (g1-tsarch, last 4 lines, sanitized)

```text
> depcruise --config .dependency-cruiser.cjs desktop


✔ no dependency violations found (57 modules, 157 dependencies cruised)
```
