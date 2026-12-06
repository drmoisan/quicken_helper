# Expected Failure — [P4-T1]

Timestamp: 2026-12-05T02-53
Command: sh SCRATCH/issue-64-taskcheck-r1.sh py "<P4-T1 files>" "-n auto <tests/sidecar/test_*.py> tests/test_import_side_effects.py" (pytest through `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest`)
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 1 failed, 394 passed. The single failure is `tests/sidecar/test_sidecar_dispatcher.py::test_handshake_lists_sorted_d3_methods`, the designed [expect-fail] test of [P4-T1].

## Expected Failing Test

- Test: `tests/sidecar/test_sidecar_dispatcher.py::test_handshake_lists_sorted_d3_methods`
- Assertion: `result["methods"] == D3_METHODS` (test_sidecar_dispatcher.py, `# Assert` block).
- Observed: `AssertionError`; at index 9 the handshake lists `orders.get` where `D3_METHODS` has `session.load_excel`, and the handshake list holds 6 more items.
- Cause (by design): the dispatcher now merges `ORDERS_HANDLERS`, so the handshake lists the six `orders.*` methods; `D3_METHODS` in `tests/sidecar/sidecar_harness.py` gains them only in [P4-T2].
- Resolution task: [P4-T2] (adds the six names to `D3_METHODS`); confirmed passing again in [P4-T3].

## Other Selected Tests

Every other selected test passed, including all tests of `tests/sidecar/test_sidecar_payloads_orders.py` and `tests/sidecar/test_sidecar_handlers_orders.py`, and `test_contract_completeness` and `test_dispatcher_messages_validate` (which read `D3_METHODS`).
