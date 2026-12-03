# Pyright Baseline

Timestamp: 2026-12-03T13-47
Command: env -u VIRTUAL_ENV poetry run pyright
EXIT_CODE: 0
Output Summary: 0 errors, 0 warnings, 0 informations. Finding count: 0.

Environment note: a first run before `env -u VIRTUAL_ENV poetry install` reported 22 errors and 1 warning, all in `tests/sidecar/sidecar_harness.py` and `tests/sidecar/test_sidecar_contract.py`, caused by `jsonschema` and `referencing` missing from the local virtual environment (both are locked dev dependencies). After the install synchronized the environment with `poetry.lock`, the recorded run reports 0 errors. This was environment drift, not source drift.
