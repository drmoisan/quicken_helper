# Ruff Baseline

Timestamp: 2026-12-02T13-15
Task: [P0-T1]
Command: env -u VIRTUAL_ENV poetry run ruff check --no-fix
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary:
- Found 17 errors. No fixes available (17 hidden fixes can be enabled with the `--unsafe-fixes` option).
- Every finding is rule UP038 (`isinstance` with a tuple of types) in a pushed-down harness file under `.claude/lib/docs/python/docs_python_native/`.
- Files and counts: call_sites.py 3, cli_argparse.py 2, cli_click.py 1, cli_typer.py 3, imports.py 2, public_api.py 3, route_sites.py 2, walk.py 1.
- No finding under `quicken_helper/` or `tests/`.
- Exit code 1 is the expected baseline result recorded by the plan; these findings leave lint scope in [P1-T4]. No finding was fixed in this task.
