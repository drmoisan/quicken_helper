# Task Check — P2-T3

Timestamp: 2026-12-05T14-58
Command: env -u VIRTUAL_ENV poetry run black <three files>; sh SCRATCH/issue-68-static.sh <three files>; env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/splits/test_upstream.py
EXIT_CODE: 0
Output Summary: Black 0 (rewrites on the first passes, then unchanged), Ruff 0 findings, Pyright 0 errors; pytest 14 passed / 0 failed, including the nine named tests of the task (`test_zero_or_absent_fees_add_no_fee_line` over absent and zero, `test_flag_reasons_map_to_item_flags` over `low_confidence`, `date_rule_review`, and a `None` category) and two supporting tests (`test_unknown_refund_position_rejected`, `test_missing_result_yields_missing_category`). `upstream.py` is 276 lines.

## Changed files

- quicken_helper/splits/upstream.py (new): `TransactionDetails` (with `from_source`), `item_categories`, `adapt_order`, `build_input_for_match`, `REFUND_KIND`.
- tests/splits/upstream_factories.py (new, test helper): synthetic stored `Order`, `MatchRow`, `ItemResult`, `SourceTransaction`.
- tests/splits/test_upstream.py (new).

## Selection

Rule: the mirrored test file of the changed production module plus every test file that imports it: `tests/splits/test_upstream.py` only.

## Commands

| Step | Command | Exit code |
|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check <three files>` | 0 |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix <three files>` | 0 (`All checks passed!`) |
| Type check | `env -u VIRTUAL_ENV poetry run pyright <three files>` | 0 (0 errors) |
| Tests | launcher `pytest tests/splits/test_upstream.py` | 0 (14 passed) |

## Design notes

- The `fees` scalar becomes one fee line of kind `FeeKind.UNKNOWN` (the builder's SB10 path), because the pure builder raises `fee_kinds_unknown` only for that kind; the plan's "one `fee` line ... (flag `fee_kinds_unknown`)" is satisfied in that form.
- A refund build keeps every order item; the returned item is re-keyed to `refund_ref(retailer, order_id, refund position)` and named in `refund_item_keys`, so the builder scopes the refund to it.
- `charge_position` is the target position only for a `charge` target of an order with more than one charge; `implied` and single-charge targets pass `None`.
- The categories passed to the builder cover exactly the order's items (an absent result becomes `ItemCategory(category=None)`), and tag overrides are limited to the order's items, so the fingerprint depends only on the transaction's own inputs.
- Corrections overlay results, including references with no stored result.
