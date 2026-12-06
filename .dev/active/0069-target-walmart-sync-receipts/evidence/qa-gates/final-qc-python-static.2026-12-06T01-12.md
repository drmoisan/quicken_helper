# Final QC — Python static (remediation cycle 1, merged tree) [P2-T1]

Timestamp: 2026-12-06T01-12
Command: env -u VIRTUAL_ENV poetry run black --check .; env -u VIRTUAL_ENV poetry run ruff check --no-fix; env -u VIRTUAL_ENV poetry run pyright; env -u VIRTUAL_ENV poetry check --lock
EXIT_CODE: 0
Output Summary:
- Black: `env -u VIRTUAL_ENV poetry run black --check .` exit 0; `429 files would be left unchanged.`; findings 0.
- Ruff: `env -u VIRTUAL_ENV poetry run ruff check --no-fix` exit 0; `All checks passed!`; findings 0.
- Pyright: `env -u VIRTUAL_ENV poetry run pyright` exit 0; `0 errors, 0 warnings, 0 informations`; findings 0.
- Lock: `env -u VIRTUAL_ENV poetry check --lock` exit 0; findings 0 (one pyproject layout warning, present in the baseline and unchanged).
- Pass type: full; Restart reason: none.
