# Task Check [P3-T6]

Timestamp: 2026-12-02T13-29
Command: grep -n -F -e 'pytest.ini' -e 'unit-test-policy.md' -e 'pip install -e .' -e '3.10' -e 'currently excluded' docs/developer-tooling.md docs/README.md; grep -c -F 'CLAUDE.md' docs/developer-tooling.md; grep -c -F 'run-test-suite.sh' docs/developer-tooling.md
EXIT_CODE: 0
Output Summary:
- Changed file: `docs/developer-tooling.md` (`CLAUDE.md` reference; `poetry install --with dev,lint`; the `logs/` precondition of the recorded deviation; Ruff `--no-fix` for check-only use and the harness exclusions; Pyright scope corrected; the launcher command for tests and for coverage; report paths `artifacts/python/lcov.info` and `artifacts/python/coverage.json`; the recommended workflow updated).
- `CLAUDE.md` references: 2. `run-test-suite.sh` references: 3. Both report paths present. `mkdir -p logs` present.
- Forbidden tokens `pytest.ini`, `unit-test-policy.md`, `pip install -e .`, `3.10`, and the "currently excluded" statement: no match in either `docs/developer-tooling.md` or `docs/README.md` (grep exit 1, the expected result). The first draft named the pyproject table `[tool.pytest.ini_options]`, which contains the substring `pytest.ini`; the text was reworded to "the pytest options table in `pyproject.toml`" so the AC-19 search is unambiguous.
- Selection: no selected tests (Markdown only). Format, lint, and type steps not applicable.
