# phase-gate.P4

Timestamp: 2026-12-03T15-56
Command: sh SCRATCH/issue-60-phasegate.sh (black --check ., ruff check --no-fix, pyright, npm run format:check, npm run lint, npm run typecheck, npm run lint:arch, then the launcher unit stage over the union)
EXIT_CODE: 0
Output Summary: Phase 4 gate, one clean pass. Black: would be left unchanged; Ruff: All checks passed!; Pyright: 0 errors; format:check, lint, typecheck, lint:arch: exit 0.
Union and rule: union of the [P4-T1] selection (tests/scripts/privacy/test_privacy_cli.py) and the [P4-T2] selection (tests/scripts/privacy) = tests/scripts/privacy. Jest: no selected tests.
Unit stage: pytest -n auto through the launcher over tests/scripts/privacy: see Output; 0 failed. Jest: no selected tests.

## Output (g4-black, last 2 lines, sanitized)

```text
All done! \u2728 \U0001f370 \u2728
190 files would be left unchanged.
```

## Output (g4-ruff, last 1 lines, sanitized)

```text
All checks passed!
```

## Output (g4-pyright, last 3 lines, sanitized)

```text
0 errors, 0 warnings, 0 informations
WARNING: there is a new pyright version available (v1.1.407 -> v1.1.414).
Please install the new version or set PYRIGHT_PYTHON_FORCE_VERSION to `latest`
```

## Output (g4-tsformat, last 4 lines, sanitized)

```text
> prettier --check desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts package.json tsconfig.json .prettierrc.json

Checking formatting...
All matched files use Prettier code style!
```

## Output (g4-tslint, last 3 lines, sanitized)

```text

> quicken-helper-desktop@0.0.0 lint
> eslint desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts
```

## Output (g4-tstypecheck, last 3 lines, sanitized)

```text

> quicken-helper-desktop@0.0.0 typecheck
> tsc --noEmit
```

## Output (g4-tsarch, last 4 lines, sanitized)

```text
> depcruise --config .dependency-cruiser.cjs desktop


✔ no dependency violations found (57 modules, 157 dependencies cruised)
```

## Output (g4-pytest, last 4 lines, sanitized)

```text
........................................................................ [ 33%]
........................................................................ [ 67%]
.....................................................................    [100%]
============================= 213 passed in 2.65s =============================
```
