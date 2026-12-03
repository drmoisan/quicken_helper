Timestamp: 2026-12-03T07-37
Command: env -u VIRTUAL_ENV poetry add --group dev jsonschema; env -u VIRTUAL_ENV poetry check --lock; git diff BASE -- pyproject.toml; python SCRATCH/issue-47-lockdiff.py SCRATCH/issue-47-base-poetry.lock poetry.lock; env -u VIRTUAL_ENV poetry run pyright tests/sidecar/sidecar_harness.py
EXIT_CODE: 0
Output Summary:
- pyproject.toml diff against BASE: one added line, `jsonschema = "^4.26.0"`, in `[tool.poetry.group.dev.dependencies]`; no other line changed.
- Lock comparer: ADDED attrs 26.1.0; ADDED jsonschema 4.26.0; ADDED jsonschema-specifications 2025.9.1; ADDED referencing 0.37.0; ADDED rpds-py 2026.9.1. No REMOVED or CHANGED line.
- poetry check --lock: exit 0 (the existing Poetry warning about `[tool.poetry.dependencies]` without `[project.dependencies]` is printed and is unrelated).
- Pyright strict on tests/sidecar/sidecar_harness.py: 0 errors, 0 warnings, 0 informations; no suppression.
- SD19 stub decision: a scratch probe importing `jsonschema.Draft202012Validator` under Pyright strict reported no missing-stub error (Pyright resolves the bundled typeshed stubs for jsonschema), so `types-jsonschema` was not added. The probe reported partially unknown members (`validate`, `iter_errors`); the contract tests reach the validator through a typed `Protocol` adapter, with no suppression.
