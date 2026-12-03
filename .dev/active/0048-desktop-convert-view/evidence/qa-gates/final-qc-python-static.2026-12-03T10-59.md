# final-qc-python-static

Timestamp: 2026-12-03T10-59
Command: env -u VIRTUAL_ENV poetry run black --check . ; ruff check --no-fix ; pyright (steps below)

## black
Command: env -u VIRTUAL_ENV poetry run black --check .
EXIT_CODE: 0
Output Summary:
```text
All done! \u2728 \U0001f370 \u2728
194 files would be left unchanged.
```

## ruff
Command: env -u VIRTUAL_ENV poetry run ruff check --no-fix
EXIT_CODE: 0
Output Summary:
```text
All checks passed!
```

## pyright
Command: env -u VIRTUAL_ENV poetry run pyright
EXIT_CODE: 0
Output Summary:
```text
0 errors, 0 warnings, 0 informations
WARNING: there is a new pyright version available (v1.1.407 -> v1.1.414).
Please install the new version or set PYRIGHT_PYTHON_FORCE_VERSION to `latest`

```

EXIT_CODE: 0
Output Summary: every step above exits 0; finding count 0 per step when EXIT_CODE is 0.
