# httpx2 MockTransport Probe - Issue 66 [P1-T1]

Timestamp: 2026-12-05T10-23
Command: `env -u VIRTUAL_ENV poetry lock`; `env -u VIRTUAL_ENV poetry check --lock`; `env -u VIRTUAL_ENV poetry install`; `env -u VIRTUAL_ENV poetry run python SCRATCH/issue-66-probe-mocktransport.py`
EXIT_CODE: 0
Output Summary: `poetry check --lock` exit 0 (it prints the existing `[project.dependencies]` migration warning, which is not a lock finding). The probe printed the line below. Installed versions: `anthropic` 2.17.0, `httpx2` 2.18.0. The `BASE` diff of `pyproject.toml` adds the one line `anthropic = "^2.16.0"`. Task-check selection: no selected tests.

MOCKTRANSPORT: PRESENT
