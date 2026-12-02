# Task Check [P1-T4]

Timestamp: 2026-12-02T13-22
Command: sh SCRATCH/issue-22-static-qc.sh (env -u VIRTUAL_ENV poetry run black --check .; env -u VIRTUAL_ENV poetry run ruff check --no-fix; env -u VIRTUAL_ENV poetry run pyright)
EXIT_CODE: 0
Output Summary:
- Changed files: `pyproject.toml` (`[tool.black] extend-exclude = '^/(\.claude|\.agents|\.codex|artifacts)/'`; `[tool.ruff] extend-exclude = [".claude", ".agents", ".codex", "artifacts"]` and `force-exclude = true`, `fix = true` kept; `[tool.pyright]` `diagnosticMode` removed and `.claude`, `.agents`, `.codex`, `artifacts`, `.dev` appended to `exclude`).
- Selection: no selected tests. Rule: no production file changed, and no test under `tests/` reads `pyproject.toml`.
- Black: exit 0, `121 files would be left unchanged.` (139 before the exclusion).
- Ruff `--no-fix`: exit 0, `All checks passed!` (the 17 baseline UP038 findings under `.claude/lib/docs/python/` are out of lint scope).
- Pyright: exit 0, `0 errors, 0 warnings, 0 informations`.
