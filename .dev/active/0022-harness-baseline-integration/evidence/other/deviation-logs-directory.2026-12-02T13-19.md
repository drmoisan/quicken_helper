# Deviation: Runtime Log Directory Precondition

Timestamp: 2026-12-02T13-19
Command: orchestrator decision recorded after the [P0-T5] stop; no command run for this record
EXIT_CODE: 0
Output Summary:
- Cause: the first [P0-T5] run (`evidence/baseline/pytest-coverage-baseline.2026-12-02T13-17.md`) exited 1 with 88 errors. Each error is `ValueError: Unable to configure handler 'file'` from a `FileNotFoundError` for `logs/app.log`. `quicken_helper/utilities/config_logging.py` (`LOGGING`) sets a rotating file handler to `logs/app.log`, and modules call `logging.config.dictConfig(LOGGING)` at import time. The `logs/` directory is ignored by `.gitignore` and absent on a fresh clone and in CI.
- Classification (orchestrator): an environment precondition, not a parallel-only failure. Production code is not changed in this feature.
- Decision (orchestrator): the orchestrator created `logs/` at the repository root on this host. The failed run artifact is kept unchanged; [P0-T5] is re-run as a new attempt with its own timestamped artifact, and the clean run is the `Phase 0 baseline`.
- Affected tasks:
  - [P2-T1]: `.github/workflows/ci.yml` gains a step named `Create runtime log directory` running `mkdir -p logs` before the pytest step.
  - [P1-T2]: the `## Toolchain` section of `CLAUDE.md` states that a fresh clone needs the `logs/` directory before tests or the application run.
  - [P3-T6]: `docs/developer-tooling.md` states the same precondition.
- Related orchestrator decision: `.dev/potential/2026-12-02-coverage-threshold-increase.md` and `.dev/potential/2026-12-02-import-time-logging-configuration.md` were created through the MCP tool. [P1-T1] therefore does not stop on interim thresholds; [P3-T3] fills the coverage entry, and the import-time-logging entry is filled in Phase 3 alongside the other entries ([P3-T2]).
- No task is added, removed, or renumbered.
