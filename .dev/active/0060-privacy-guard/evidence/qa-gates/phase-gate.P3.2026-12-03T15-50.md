# phase-gate.P3

Timestamp: 2026-12-03T15-50
Command: sh SCRATCH/issue-60-phasegate.sh (black --check ., ruff check --no-fix, pyright, npm run format:check, npm run lint, npm run typecheck, npm run lint:arch, then the launcher unit stage over the union)
EXIT_CODE: 0
Output Summary: Phase 3 gate, one clean pass. Black: would be left unchanged; Ruff: All checks passed!; Pyright: 0 errors; format:check, lint, typecheck, lint:arch: exit 0.
Union and rule: union of the [P3-T1] and [P3-T2] selections = tests/scripts/privacy/test_privacy_sources.py, tests/scripts/privacy/test_privacy_baseline.py. Jest: no selected tests.
Unit stage: pytest -n auto through the launcher: 43 passed, 0 failed. Jest: no selected tests.

## Output (g3-black, last 2 lines, sanitized)

```text
All done! \u2728 \U0001f370 \u2728
188 files would be left unchanged.
```

## Output (g3-ruff, last 1 lines, sanitized)

```text
All checks passed!
```

## Output (g3-pyright, last 3 lines, sanitized)

```text
0 errors, 0 warnings, 0 informations
WARNING: there is a new pyright version available (v1.1.407 -> v1.1.414).
Please install the new version or set PYRIGHT_PYTHON_FORCE_VERSION to `latest`
```

## Output (g3-tsformat, last 4 lines, sanitized)

```text
> prettier --check desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts package.json tsconfig.json .prettierrc.json

Checking formatting...
All matched files use Prettier code style!
```

## Output (g3-tslint, last 3 lines, sanitized)

```text

> quicken-helper-desktop@0.0.0 lint
> eslint desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts
```

## Output (g3-tstypecheck, last 3 lines, sanitized)

```text

> quicken-helper-desktop@0.0.0 typecheck
> tsc --noEmit
```

## Output (g3-tsarch, last 4 lines, sanitized)

```text
> depcruise --config .dependency-cruiser.cjs desktop


✔ no dependency violations found (57 modules, 157 dependencies cruised)
```

## Output (g3-pytest, last 4 lines, sanitized)

```text
24 workers [43 items]

...........................................                              [100%]
============================= 43 passed in 2.52s ==============================
```
