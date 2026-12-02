# Final QC: Python Static (issue #24)

Timestamp: 2026-12-02T14-46
Command: sh SCRATCH/issue-24-static.sh final (runs the four commands below from the repository root)
EXIT_CODE: 0
Output Summary:
- Format: `env -u VIRTUAL_ENV poetry run black --check .` — EXIT_CODE 0; `121 files would be left unchanged.`; findings 0.
- Lint: `env -u VIRTUAL_ENV poetry run ruff check --no-fix` — EXIT_CODE 0; `All checks passed!`; findings 0.
- Type check: `env -u VIRTUAL_ENV poetry run pyright` — EXIT_CODE 0; `0 errors, 0 warnings, 0 informations`; findings 0.
- Lock check: `env -u VIRTUAL_ENV poetry check --lock` — EXIT_CODE 0; findings 0 (the pre-existing Poetry warning about `[project.dependencies]` is printed, as at baseline).
- Compared with the Phase 0 static baselines (`evidence/baseline/black-baseline.2026-12-02T14-33.md`, `ruff-baseline.2026-12-02T14-33.md`, `pyright-baseline.2026-12-02T14-33.md`, `poetry-lock-baseline.2026-12-02T14-33.md`): unchanged.
- One clean pass; no step failed or rewrote a file.

Plan task: [P3-T1]
