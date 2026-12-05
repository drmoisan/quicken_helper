# Execution Stop - Remediation Cycle 1 at [P1-T4]

Timestamp: 2026-12-05T06-55
Command: sh SCRATCH/issue-64-taskcheck-rc1.sh "quicken_helper/sidecar/handlers_settings.py"
EXIT_CODE: 1
Output Summary: The [P1-T4] task check's selection run gave 1 failed and 430 passed. The failing test is tests/sidecar/test_sidecar_contract.py::test_dispatcher_messages_validate (`assert answered == set(D3_METHODS)`; orders.get, orders.match.pair, and orders.match.unpair are not answered with a result). The three [P1-T3] tests now pass. Execution stops under the plan's `## Stop Conditions`: a needed edit outside the allowed file set, and a failing test whose disposition in the plan ("unchanged") does not hold.

## Cause

- `Session.__init__` in tests/sidecar/test_sidecar_contract.py seeds `SidecarState(orders_backend=self.orders.backend)` with an in-memory backend, but its `SidecarServices` injects no `orders_backend` factory, so the field keeps the production default `default_orders_backend`.
- `drive_all_methods` sends `settings.update` (`{"changes": {"grocery": {"analysis_enabled": false}}}`) before the `orders.*` calls. With [P1-T4], every successful update calls `SidecarState.drop_orders_backend()`, so the next `orders.*` request rebuilds the backend through `default_orders_backend`. That function uses `default_foundation().selector().database()`, the storage selected under the user data directory, not the seeded in-memory database. The seeded order is absent there, so orders.get, orders.match.unpair, and orders.match.pair answer errors.
- Side effect observed: orders.list, orders.match.run, and orders.match.list answered with results. The rebuilt backend therefore opened the default storage of the host during this one task-check run. No later run was made. That storage may now hold the orders tables or a match-run record from that run; the test data is synthetic.

## Plan defect

- [P1-T4] `Existing tests` names "the `settings.update` case of `tests/sidecar/test_sidecar_contract.py`" as unchanged because "their states hold no orders backend". That is incorrect: the contract `Session` state holds a seeded orders backend, and the same session sends `orders.*` after `settings.update`.
- The plan's allowed file set does not include tests/sidecar/test_sidecar_contract.py.

## Required change (plan delta for the planner)

- Add tests/sidecar/test_sidecar_contract.py to the allowed file set, and in [P1-T4] (or a task before it) change `Session.__init__` to inject `orders_backend=lambda: self.orders.backend` into its `SidecarServices`, so a rebuild after `settings.update` returns the seeded in-memory backend and no test reaches the production storage default. Update the [P1-T4] `Existing tests` disposition for that test to "updated, because the handler now drops the seeded backend after settings.update".
- Optional and in the same family: audit other tests that place a backend in `SidecarState` with default services and then send `settings.update` (a search of tests/ for `orders_backend=` with no `orders_backend` factory in `SidecarServices`). The [P1-T4] selection run showed no other failure.

## Tree state at stop (uncommitted)

- Modified: quicken_helper/sidecar/context.py ([P1-T1]), tests/sidecar/test_sidecar_context.py ([P1-T1]), tests/sidecar/orders_harness.py ([P1-T2]), quicken_helper/sidecar/handlers_settings.py ([P1-T4], task check failing).
- New: tests/sidecar/test_sidecar_settings_orders_refresh.py ([P1-T3]) and the cycle's evidence files.
- Checked tasks: [P0-T1], [P1-T1], [P1-T2], [P1-T3]. Unchecked: [P1-T4], [P1-T5], [P2-T1] to [P2-T4]. No commit was made.
