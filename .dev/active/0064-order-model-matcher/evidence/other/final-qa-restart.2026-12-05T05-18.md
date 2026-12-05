# Final QA Restart — [P6-T4] File-Size Finding

Timestamp: 2026-12-05T05-18
Command: sh SCRATCH/issue-64-taskcheck-r1.sh py "<split files>" "<selection>"; sh SCRATCH/issue-64-taskcheck-r1.sh ts "<split files>" "<selection>"
EXIT_CODE: 0
Output Summary: the first [P6-T4] scope check found two new test files at or above 500 logical lines (`tests/sidecar/test_sidecar_handlers_orders.py` 628, `tests/desktop/renderer/orders/OrdersView.test.tsx` 523), which fails the plan rule that every new file stays below 500 logical lines. Both were split without changing any test body or assertion; the task checks of the split pass (pytest 113 passed; Jest 2 suites, 16 passed). The final QA loop restarts at [P6-T1].

## Change

- `tests/sidecar/orders_harness.py`: gains the shared helpers `loaded`, `target`, `ref`, `error_of`, `run_empty` and the constants `O1`, `O2`, `BEFORE_START`, moved unchanged (docstrings expanded) from `test_sidecar_handlers_orders.py`.
- `tests/sidecar/test_sidecar_handlers_orders_match.py` (new): the moved tests `test_match_list_returns_matches_reviews_candidates`, `test_match_list_candidates_empty_without_qif`, `test_match_pair_reasons`, `test_match_pair_without_qif`, `test_match_unpair_reasons`, `test_match_unpair_returns_matches`.
- `tests/sidecar/test_sidecar_handlers_orders.py`: keeps the `orders.list`, `orders.get`, `orders.match.run`, busy, and backend tests; imports the helpers from `orders_harness`.
- `tests/desktop/renderer/orders/ordersViewFixtures.ts` (new support module): the synthetic payloads and render helpers formerly at the top of `OrdersView.test.tsx`.
- `tests/desktop/renderer/orders/OrdersView.pairing.test.tsx` (new): the moved tests `pair offers only candidates with an equal amount`, `pair offers a credit of the expected amount for a refund`, `pair sends orders.match.pair and refreshes`, `unpair sends orders.match.unpair and refreshes`, `refused pair and unpair calls show an alert and refresh nothing`.
- `tests/desktop/renderer/orders/OrdersView.test.tsx`: keeps the remaining eleven tests; imports the fixtures.

This is a mechanical file-size micro-action within [P6-T4] (same precedent as the `match_strategies.py` and `fake_clock.py` placements recorded in the [P2-T2] and [P3-T1] task checks). No production file changed.

## Task Checks

| Language | Selection | Format | Lint | Type check | Tests |
|---|---|---|---|---|---|
| Python | `test_sidecar_handlers_orders.py`, `test_sidecar_handlers_orders_match.py`, `test_sidecar_contract.py` (the importers of `orders_harness`) | 0 | 0 | 0 | 0 (113 passed) |
| TypeScript | `OrdersView.test.tsx`, `OrdersView.pairing.test.tsx` (the importers of `ordersViewFixtures.ts`) | 0 | 0 | 0 | 0 (16 passed) |

Launcher exit 75 queue timeouts (ten retries while other repositories held the lock) are recorded as queue timeouts, not failures.
