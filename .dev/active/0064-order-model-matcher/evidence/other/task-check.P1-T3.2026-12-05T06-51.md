# Task Check - Remediation Cycle 1 [P1-T3] [expect-fail]

Timestamp: 2026-12-05T06-51
Command: sh SCRATCH/issue-64-taskcheck-rc1.sh "tests/sidecar/test_sidecar_settings_orders_refresh.py"
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: black 0 (1 file would be left unchanged), ruff 0 (All checks passed!), pyright 0 (0 errors), selection run 1 (3 failed, 428 passed). The three failures are exactly the named [expect-fail] tests; see evidence/regression-testing/expected-fail.P1-T3.2026-12-05T06-51.md. New file: 293 lines (below the 300-line bound; an earlier draft of 322 lines was trimmed and the check re-run).

Changed files: tests/sidecar/test_sidecar_settings_orders_refresh.py (new)
Selection: tests/sidecar/ (rule: the new test file lies under tests/sidecar/, the plan's `### Test Selection` union).

| Step | Command | EXIT_CODE |
|---|---|---|
| Format | env -u VIRTUAL_ENV poetry run black --check tests/sidecar/test_sidecar_settings_orders_refresh.py | 0 |
| Lint | env -u VIRTUAL_ENV poetry run ruff check --no-fix tests/sidecar/test_sidecar_settings_orders_refresh.py | 0 |
| Type check | env -u VIRTUAL_ENV poetry run pyright tests/sidecar/test_sidecar_settings_orders_refresh.py | 0 |
| Selection | env -u VIRTUAL_ENV sh WT/.claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest -n auto WT/tests/sidecar | 1 (expected; 3 named failures) |
