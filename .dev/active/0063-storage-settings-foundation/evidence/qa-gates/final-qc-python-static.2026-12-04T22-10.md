# final-qc-python-static

Timestamp: 2026-12-04T22-10
Command: sh SCRATCH/issue-63-final-py.sh (poetry run black --check .; poetry run ruff check --no-fix; poetry run pyright; poetry check --lock)
EXIT_CODE: 0
Output Summary:
- Step 1 format: poetry run black --check . | EXIT_CODE 0 | findings 0 (234 files would be left unchanged)
- Step 2 lint: poetry run ruff check --no-fix | EXIT_CODE 0 | findings 0 (All checks passed!)
- Step 3 type check: poetry run pyright | EXIT_CODE 0 | findings 0 (0 errors, 0 warnings, 0 informations)
- Step 4 lock check: poetry check --lock | EXIT_CODE 0 | findings 0 errors (one pre-existing Poetry warning about the [tool.poetry.dependencies] layout, not an error)
- Restart history: the first loop pass was clean statically; the restart was caused by the coverage drop of scripts/privacy/sources.py (see final-qc-pytest), and this artifact records the clean static pass of the restarted loop.
