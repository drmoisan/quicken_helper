# task-check.P7-T1

Timestamp: 2026-12-03T16-02
Command: sh SCRATCH/issue-60-taskcheck.sh (black --check, ruff check --no-fix, pyright on the task's Python files, or prettier --check, eslint, npm run typecheck for TypeScript; then the selection through run-test-suite.sh)
EXIT_CODE: 0
Output Summary: Changed files: tests/controllers/test_transfer_guard.py
Selection and rule: tests/controllers/test_transfer_guard.py
Stage exit codes: black=exit 0; ruff=exit 0; pyright=exit 0; pytest=exit 0;
Result: Black: 1 file would be left unchanged; Ruff: All checks passed!; Pyright: 0 errors; pytest 14 passed, 0 failed, including the new [ ] -> True case.

## Output (p7t1-black, last 2 lines, sanitized)

```text
All done! \u2728 \U0001f370 \u2728
1 file would be left unchanged.
```

## Output (p7t1-ruff, last 1 lines, sanitized)

```text
All checks passed!
```

## Output (p7t1-pyright, last 3 lines, sanitized)

```text
0 errors, 0 warnings, 0 informations
WARNING: there is a new pyright version available (v1.1.407 -> v1.1.414).
Please install the new version or set PYRIGHT_PYTHON_FORCE_VERSION to `latest`
```

## Output (p7t1-pytest, last 6 lines, sanitized)

```text
plugins: hypothesis-6.170.27, cov-7.0.0, xdist-3.8.0
created: 24/24 workers
24 workers [14 items]

..............                                                           [100%]
============================= 14 passed in 2.59s ==============================
```
