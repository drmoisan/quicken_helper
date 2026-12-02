# Python static final QC

Timestamp: 2026-12-02T16-58
Command: env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright
EXIT_CODE: 0
Output Summary: Black exit 0, 121 files would be left unchanged, 0 findings. Ruff exit 0, all checks passed, 0 findings. Pyright exit 0, 0 errors, 0 warnings.
