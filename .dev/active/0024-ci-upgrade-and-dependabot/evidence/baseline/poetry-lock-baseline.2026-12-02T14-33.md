# Poetry Lock Check Baseline (Phase 0, issue #24)

Timestamp: 2026-12-02T14-33
Command: env -u VIRTUAL_ENV poetry check --lock
EXIT_CODE: 0
Output Summary:
- Exit 0: `poetry.lock` is consistent with `pyproject.toml`.
- One pre-existing Poetry warning was printed: `[tool.poetry.dependencies]` is set but `[project.dependencies]` is not and `dependencies` is not in `[project.dynamic]`. A warning does not change the exit code; it is recorded as found and is not fixed in this feature.

Plan task: [P0-T1]
