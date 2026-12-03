# phase-gate.P7

Timestamp: 2026-12-03T16-04
Command: sh SCRATCH/issue-60-phasegate.sh (black --check ., ruff check --no-fix, pyright, npm run format:check, npm run lint, npm run typecheck, npm run lint:arch, then the launcher unit stage over the union)
EXIT_CODE: 0
Output Summary: Phase 7 gate, one clean pass. Black: would be left unchanged; Ruff: All checks passed!; Pyright: 0 errors; format:check, lint, typecheck, lint:arch: exit 0.
Union and rule: union of [P7-T1] to [P7-T3]: pytest tests/controllers/test_transfer_guard.py, tests/sidecar/test_sidecar_context.py; Jest tests/desktop/renderer/merge/rowFormat.test.ts, TransactionMatchView.transfers.test.tsx, mergeSourceScan.test.ts, transactionMatchReducer.test.ts.
Unit stage: pytest 27 passed, 0 failed; Jest 4 suites, 44 tests passed, 0 failed.

## Output (g7-black, last 2 lines, sanitized)

```text
All done! \u2728 \U0001f370 \u2728
190 files would be left unchanged.
```

## Output (g7-ruff, last 1 lines, sanitized)

```text
All checks passed!
```

## Output (g7-pyright, last 3 lines, sanitized)

```text
0 errors, 0 warnings, 0 informations
WARNING: there is a new pyright version available (v1.1.407 -> v1.1.414).
Please install the new version or set PYRIGHT_PYTHON_FORCE_VERSION to `latest`
```

## Output (g7-tsformat, last 4 lines, sanitized)

```text
> prettier --check desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts package.json tsconfig.json .prettierrc.json

Checking formatting...
All matched files use Prettier code style!
```

## Output (g7-tslint, last 3 lines, sanitized)

```text

> quicken-helper-desktop@0.0.0 lint
> eslint desktop tests/desktop eslint.config.mjs jest.config.cjs run-jest.cjs .dependency-cruiser.cjs vite.config.ts vite.desktop.config.ts
```

## Output (g7-tstypecheck, last 3 lines, sanitized)

```text

> quicken-helper-desktop@0.0.0 typecheck
> tsc --noEmit
```

## Output (g7-tsarch, last 4 lines, sanitized)

```text
> depcruise --config .dependency-cruiser.cjs desktop


✔ no dependency violations found (57 modules, 157 dependencies cruised)
```

## Output (g7-pytest, last 4 lines, sanitized)

```text
24 workers [27 items]

...........................                                              [100%]
============================= 27 passed in 3.39s ==============================
```

## Output (g7-jest, last 4 lines, sanitized)

```text
Tests:       44 passed, 44 total
Snapshots:   0 total
Time:        0.767 s, estimated 1 s
Ran all test suites matching tests/desktop/renderer/merge/rowFormat.test.ts|tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx|tests/desktop/renderer/merge/mergeSourceScan.test.ts|tests/desktop/renderer/merge/transactionMatchReducer.test.ts.
```
