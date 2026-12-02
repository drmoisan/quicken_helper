# Launcher Fail-Before Run (AC-12)

Timestamp: 2026-12-02T13-16
Task: [P0-T3]
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest
EXIT_CODE: 4
ExpectedExitCode: 4
Output Summary:
- pytest usage error before any test ran: `pytest: error: unrecognized arguments: -n`.
- pytest reported `pytest.ini` as the inifile; `pytest-xdist` is not installed, so the launcher's `-n auto` argument is rejected.
- This is the fail-before evidence for AC-12; the pass-after run is [P4-T3].
