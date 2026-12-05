# Expected-Fail Evidence - Remediation Cycle 1 [P1-T3]

Timestamp: 2026-12-05T06-51
Command: env -u VIRTUAL_ENV sh WT/.claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest -n auto WT/tests/sidecar
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 3 failed, 428 passed. The only failures are the three [expect-fail] tests of [P1-T3], each failing on an assertion before [P1-T4] (handle_settings_update does not yet drop the cached orders backend). test_failed_settings_update_keeps_orders_backend (3 parametrized cases) passes, as the plan states.

| Test | Failed assertion | Observed |
|---|---|---|
| tests/sidecar/test_sidecar_settings_orders_refresh.py::test_settings_update_storage_change_rebuilds_orders_backend | `assert len(counting.built) == 2` | `assert 1 == 2` (the factory was not called again after settings.update) |
| tests/sidecar/test_sidecar_settings_orders_refresh.py::test_settings_update_sync_start_excludes_order_in_list | `assert statuses(after) == [(O1, "excluded")]` | O1 still reported `unmatched` after the sync start moved to 2025-06-01 |
| tests/sidecar/test_sidecar_settings_orders_refresh.py::test_settings_update_sync_start_refuses_pair_with_order_excluded | `assert "error" in answer` | orders.match.pair returned a result with a `manual` match instead of the -32602 `order_excluded` refusal |

Launcher: two queue timeouts (exit 75, machine lock held by another repository's Pester suite) before the run; recorded as queue timeouts, not failures.
