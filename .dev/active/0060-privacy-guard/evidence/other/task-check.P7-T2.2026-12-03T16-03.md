# task-check.P7-T2

Timestamp: 2026-12-03T16-03
Command: sh SCRATCH/issue-60-taskcheck.sh (black --check, ruff check --no-fix, pyright on the task's Python files, or prettier --check, eslint, npm run typecheck for TypeScript; then the selection through run-test-suite.sh)
EXIT_CODE: 1
Output Summary: Changed files: desktop/renderer/merge/rowFormat.ts, tests/desktop/renderer/merge/rowFormat.test.ts, tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx
Selection and rule: tests/desktop/renderer/merge/rowFormat.test.ts, TransactionMatchView.transfers.test.tsx, mergeSourceScan.test.ts, transactionMatchReducer.test.ts
Stage exit codes: tsformat=exit 0; tslint=exit 0; tstypecheck=exit 0; jest=exit 0; jestcov=exit 1;
Result: Prettier: All matched files use Prettier code style!; ESLint exit 0; tsc exit 0; Jest selection 4 suites, 44 tests passed, exit 0. Coverage run (--coverage --collectCoverageFrom=desktop/renderer/merge/rowFormat.ts, log p7t2-jestcov): rowFormat.ts 100% statements, branches, functions, lines; that run exits 1 only because jest.config.cjs applies per-file thresholds to the 43 other desktop/ files, which the restricted collectCoverageFrom leaves without data (message: Coverage data ... was not found); the full-suite coverage in [P8-T2] is the threshold check.

## Output (p7t2-tsformat, last 2 lines, sanitized)

```text
Checking formatting...
All matched files use Prettier code style!
```

## Output (p7t2-tslint, last 0 lines, sanitized)

```text
```

## Output (p7t2-tstypecheck, last 3 lines, sanitized)

```text

> quicken-helper-desktop@0.0.0 typecheck
> tsc --noEmit
```

## Output (p7t2-jest, last 6 lines, sanitized)

```text

Test Suites: 4 passed, 4 total
Tests:       44 passed, 44 total
Snapshots:   0 total
Time:        0.801 s, estimated 1 s
Ran all test suites matching tests/desktop/renderer/merge/rowFormat.test.ts|tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx|tests/desktop/renderer/merge/mergeSourceScan.test.ts|tests/desktop/renderer/merge/transactionMatchReducer.test.ts.
```

## Output (p7t2-jestcov, last 6 lines, sanitized)

```text

Test Suites: 4 passed, 4 total
Tests:       44 passed, 44 total
Snapshots:   0 total
Time:        1.25 s
Ran all test suites matching tests/desktop/renderer/merge/rowFormat.test.ts|tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx|tests/desktop/renderer/merge/mergeSourceScan.test.ts|tests/desktop/renderer/merge/transactionMatchReducer.test.ts.
```
