# phase-gate.P2

Timestamp: 2026-12-03T15-44
Command: sh SCRATCH/issue-60-phasegate.sh (black --check ., ruff check --no-fix, pyright, npm run format:check, npm run lint, npm run typecheck, npm run lint:arch, then the launcher unit stage over the union)
EXIT_CODE: 0
Output Summary: Phase 2 gate, one clean pass. Black: would be left unchanged; Ruff: All checks passed!; Pyright: 0 errors; format:check, lint, typecheck, lint:arch: exit 0.
Union and rule: union of the [P2-T1] to [P2-T3] selections = tests/scripts/privacy/test_privacy_rules.py (mirrored test of scripts/privacy/rules.py; no other reader under tests/). Jest: no selected tests.
Unit stage: pytest -n auto through the launcher: 125 passed, 0 failed. Jest: no selected tests. Note: [P2-T3] is unchecked (rules.py 713 lines vs the under-500 target); see execution-stop record.

## Output (g2-black, last 2 lines, sanitized)

```text
All done! \u2728 \U0001f370 \u2728
184 files would be left unchanged.
```

## Output (g2-ruff, last 1 lines, sanitized)

```text
All checks passed!
```

## Output (g2-pyright, last 3 lines, sanitized)

```text
0 errors, 0 warnings, 0 informations
WARNING: there is a new pyright version available (v1.1.407 -> v1.1.414).
Please install the new version or set PYRIGHT_PYTHON_FORCE_VERSION to `latest`
```

## Output (g2-tsformat, last 4 lines, sanitized)

```text
> prettier --check desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts package.json tsconfig.json .prettierrc.json

Checking formatting...
All matched files use Prettier code style!
```

## Output (g2-tslint, last 3 lines, sanitized)

```text

> quicken-helper-desktop@0.0.0 lint
> eslint desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts
```

## Output (g2-tstypecheck, last 3 lines, sanitized)

```text

> quicken-helper-desktop@0.0.0 typecheck
> tsc --noEmit
```

## Output (g2-tsarch, last 4 lines, sanitized)

```text
> depcruise --config .dependency-cruiser.cjs desktop


✔ no dependency violations found (57 modules, 157 dependencies cruised)
```

## Output (g2-pytest, last 4 lines, sanitized)

```text

........................................................................ [ 57%]
.....................................................                    [100%]
============================= 125 passed in 2.58s =============================
```
