# Phase 0 baseline — Python static (P0-T2)

Timestamp: 2026-12-05T13-47
Command: env -u VIRTUAL_ENV poetry run black --check .
EXIT_CODE: 0
Output Summary: `360 files would be left unchanged.` 0 findings.

## Ruff

Timestamp: 2026-12-05T13-47
Command: env -u VIRTUAL_ENV poetry run ruff check --no-fix
EXIT_CODE: 0
Output Summary: `All checks passed!` 0 findings.

## Pyright

Timestamp: 2026-12-05T13-47
Command: env -u VIRTUAL_ENV poetry run pyright
EXIT_CODE: 0
Output Summary: `0 errors, 0 warnings, 0 informations` (strict mode). The tool also printed a notice that a newer Pyright release exists (v1.1.407 installed); not a finding.
