# Fail-Before — `auto_match` Interruption Keeps Prior Pairs (AC-17) [P5-T1]

Timestamp: 2026-12-03T03-41
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/controllers/test_match_session_progress.py
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 1 failed, 1 passed, against the unmodified `quicken_helper/controllers/match_session.py`. The failure is the named `[expect-fail]` test with `AssertionError`; the labeled control passes. Black, Ruff, and Pyright are clean on the new test file.

## Failing node

- `tests/controllers/test_match_session_progress.py::test_auto_match_interrupted_midway_keeps_prior_pairs`
  - Exception: `AssertionError: assert [(0, 0)] == [(2, 2)]`
  - Cause: `auto_match` calls `self._links.clear()` (discarding the manual pair `(2, 2)`) and links `(0, 0)` into the session registry before the second `compare_txn` call raises `OperationCancelledError`, so the registry is left partly rebuilt.

## Passing control

- `tests/controllers/test_match_session_progress.py::test_auto_match_ignores_manual_pair_on_its_candidate` (on success, the manual pair `(1, 0)` is discarded and `pair_indices()` is `[(0, 0)]`).

## Static checks on the new test file

| Step | Exit | Result |
|---|---|---|
| `black --check` | 0 | 1 file would be left unchanged |
| `ruff check --no-fix` | 0 | All checks passed! |
| `pyright` | 0 | 0 errors |
