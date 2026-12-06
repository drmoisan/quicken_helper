# Remediation gate P1

Timestamp: 2026-12-06T00-23
Command: npm run format:check; npm run lint; npm run typecheck; npm run lint:arch; launcher jest --coverage over the union
EXIT_CODE: 0
Output Summary: static stages 0 findings, exit 0 each. Jest union: 3 suites, 22 tests passed, 0 failed. OrdersView.tsx lines 100% (76/76), branches 100% (25/25), functions 100%, statements 100%; baseline 100%, no drop. Python gate N/A (no Python file changed).

- Union: tests/desktop/renderer/orders/OrdersView.test.tsx, tests/desktop/renderer/orders/OrdersView.pairing.test.tsx, tests/desktop/renderer/app.test.tsx. Rule: mirrored test of the changed file, tests naming it, and the test that renders the default Orders view.
- Note: the scoped coverage run exits 1 because per-file thresholds of unrelated desktop files are unmet when only the union runs (for example quicken-helper-client.ts); no OrdersView.tsx threshold failure appears. The full-suite run in P2-T2 evaluates every threshold.
