# Final QC - Python static

Timestamp: 2026-12-05T00-31
Command: env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright (through SCRATCH/issue-67-static.sh)
EXIT_CODE: 0
Head: 1ece43763f86ff8d967581a1548ff689cab6291b
Output Summary:
- Black: `poetry run black --check .`, exit 0, findings 0 (272 files would be left unchanged).
- Ruff: `poetry run ruff check --no-fix`, exit 0, findings 0 (All checks passed!).
- Pyright: `poetry run pyright`, exit 0, findings 0 (0 errors, 0 warnings, 0 informations).
- No step rewrote a file; `git status --porcelain` was empty after the run, so the measured tree is the Head commit.
