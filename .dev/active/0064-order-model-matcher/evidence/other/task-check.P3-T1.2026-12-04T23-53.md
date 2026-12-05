# Task Check [P3-T1]

Timestamp: 2026-12-04T23-53
Command: sh SCRATCH/issue-64-taskcheck.sh py "tests/orders" "tests/orders"
EXIT_CODE: 0
Output Summary: black 0, ruff 0 (All checks passed!), pyright 0 (0 errors), pytest selection tests/orders 276 passed, 0 failed.

- Changed files: new tests/orders/matching/test_match_properties.py; new tests/orders/match_strategies.py; tests/orders/strategies.py.
- Placement: `match_scenarios()` (with `MatchScenario`) and the existing `matching_order` and `source_txn` builders live in tests/orders/match_strategies.py, and tests/orders/strategies.py re-exports all four names, so `from tests.orders.strategies import match_scenarios` works as the task states. Reason: adding the strategy to strategies.py would have taken it above the plan's 500-line limit for new files (strategies.py is now 401 lines, match_strategies.py 271).
- Strategy contract implemented: `sync_start` 2025-01-10; one to four orders of `example-retailer` with ids `SYN-ORDER-0000` onward; order dates 2025-01-05 to 2025-01-20; zero to two charges and zero or one refund; amounts from 10.00, 20.00, 30.00; refund dates from the order-date range or `None`; one returned item with omitted line amounts; the five component totals `None`; `charges_complete` `False`; total `None` or from the amount set; zero to six transactions with amounts of either sign, dates 2025-01-05 to 2025-01-31 or `None`, a drawn transfer flag, and keys from `transaction_key` with ordinal equal to the index; pinned pairs as a one-to-one partial assignment of shuffled targets to shuffled keys; rejections as a unique subset of every (target, key) combination.
- Properties passing (derandomized, no example database): test_result_invariant_under_permutation, test_no_key_used_twice_with_pinned, test_pairs_have_exact_signed_amount_and_window_date, test_no_target_before_sync_start, test_multi_candidate_targets_are_ambiguous, test_pinned_targets_and_keys_absent.
