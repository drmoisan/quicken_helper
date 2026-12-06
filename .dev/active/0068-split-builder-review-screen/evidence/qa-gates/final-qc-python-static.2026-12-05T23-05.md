# Final QC — Python static (P5-T1, restart pass 2)

Timestamp: 2026-12-05T23-04
Command: env -u VIRTUAL_ENV poetry run black --check .; env -u VIRTUAL_ENV poetry run ruff check --no-fix; env -u VIRTUAL_ENV poetry run pyright
EXIT_CODE: 0
Restart reason: `npm run format:check` exited 1 in the restart pass (Prettier finding in `tests/desktop/renderer/app.test.tsx`); `npx prettier --write` rewrote that file.
Output Summary: Black 0 findings (397 files would be left unchanged), Ruff 0 findings (`All checks passed!`), Pyright 0 errors, 0 warnings, 0 informations. No file rewritten.

| Step | Command | Exit code | Findings |
|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 (397 files would be left unchanged) |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 (`All checks passed!`) |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 errors, 0 warnings, 0 informations |
