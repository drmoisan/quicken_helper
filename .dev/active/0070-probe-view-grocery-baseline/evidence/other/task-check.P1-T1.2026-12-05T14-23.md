# Task Check P1-T1

Timestamp: 2026-12-05T14-23
Task: [P1-T1] grocery package, `model.py`, `ports.py`

## Changed files

- `quicken_helper/grocery/__init__.py` (new, no import)
- `quicken_helper/grocery/model.py` (new, 485 lines)
- `quicken_helper/grocery/ports.py` (new, 210 lines)
- `tests/grocery/grocery_fakes.py` (new test support: in-memory fakes of the five ports)
- `tests/grocery/test_grocery_model.py` (new)
- `tests/grocery/test_grocery_ports.py` (new)

## Selection

`tests/grocery/` (rule: mirrored test files of the changed production files, plus every test file that imports a changed module).

## Commands

Command: `env -u VIRTUAL_ENV poetry run black quicken_helper/grocery tests/grocery`
EXIT_CODE: 0
Output Summary: 6 files left unchanged.

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright quicken_helper/grocery tests/grocery`
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery --cov=quicken_helper.grocery --cov-branch --cov-report=term-missing`
EXIT_CODE: 0 (74 passed; informational, not gate evidence: `model.py` and `ports.py` 100% line and branch)

## Acceptance

- `test_model_rejects_non_decimal_or_negative_amount` is parametrized over 16 money fields of 6 dataclasses with an `int`, a `str`, and `Decimal("-0.01")`; each raises.
- `test_grocery_item_accepts_none_unit_price_and_line_total` passes (D-R04).
- `test_judgment_request_has_exactly_description_and_merchant` passes.
- `test_fakes_satisfy_each_protocol` passes and Pyright strict accepts the typed assignments.

## Deviations and design notes

- Protocol method bodies are a docstring followed by `...`, not docstring-only: Pyright strict reports `reportReturnType` for a docstring-only body with a non-`None` return type. This matches `CategorizerLlm` in `quicken_helper/categorization/llm_client.py`. The lines are not counted as statements by coverage.
- `model.py` also holds the value types that the Protocols need and that the plan does not name: `BaselineQuery`, `TransactionSummary` (transaction key, order key, purchase date, merchant, and `TransactionBuckets`), `PriceCacheEntry`, `GroceryCorrection`, `OverrideStatus`, and the list types `BaselineMapping`, `ListEntry`, `GroceryLists`, `LoadedLists`. They are in `model.py` so that `ports.py` and `analysis.py` import no I/O module (`overrides`, `lists_store`).
- `GroceryLine` carries `transaction_key` and the stored `description`, and `TransactionSummary` carries `purchase_date` and `merchant`, because the FR-27 report rows need them. The Phase 3 DDL of `grocery_item_analysis` and `grocery_transaction_summary` (P3-T1) needs columns for these fields beside those of research section 4.5.
- No suppression comment is used.
