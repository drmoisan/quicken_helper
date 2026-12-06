# Python Static Baseline (P0-T1)

Tree: integration branch tip (epic/all-in-one-helper-integration, children 63 and 64 merged), on branch feature/amazon-export-adapter-65-exec-r1.

## Step 1 - Format

Timestamp: 2026-12-05T09-18
Command: env -u VIRTUAL_ENV poetry run black --check .
EXIT_CODE: 0
Output Summary: 316 files would be left unchanged. Findings: 0.

## Step 2 - Lint

Timestamp: 2026-12-05T09-18
Command: env -u VIRTUAL_ENV poetry run ruff check --no-fix
EXIT_CODE: 0
Output Summary: All checks passed! Findings: 0.

## Step 3 - Type check

Timestamp: 2026-12-05T09-18
Command: env -u VIRTUAL_ENV poetry run pyright
EXIT_CODE: 0
Output Summary: 0 errors, 0 warnings, 0 informations. Findings: 0.
