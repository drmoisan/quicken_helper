# Task Check P3-T4

Timestamp: 2026-12-05T22-27
Task: [P3-T4] grocery judge over the upstream classification request builder

## Changed files

- `quicken_helper/grocery/judge.py` (new: `ClaudeGroceryJudge`, `GROCERY_INSTRUCTIONS`, `build_grocery_response_schema`, `parse_judgment_reply`; 336 lines)
- `tests/grocery/test_grocery_judge.py` (new; 492 lines)

## Selection and rule

Rule: the mirrored test file of the changed production file, plus every test file that imports the module. Selection: `tests/grocery/test_grocery_judge.py` (no other test file imports `quicken_helper.grocery.judge`).

## Commands

Command: `env -u VIRTUAL_ENV poetry run black quicken_helper/grocery/judge.py tests/grocery/test_grocery_judge.py`
EXIT_CODE: 0
Output Summary: 2 files left unchanged on the last run.

Command: `env -u VIRTUAL_ENV poetry run ruff check --no-fix quicken_helper/grocery/judge.py tests/grocery/test_grocery_judge.py`
EXIT_CODE: 0 (All checks passed)

Command: `env -u VIRTUAL_ENV poetry run pyright quicken_helper/grocery/judge.py tests/grocery/test_grocery_judge.py`
EXIT_CODE: 0 (0 errors, 0 warnings)

Command: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/grocery/test_grocery_judge.py -q -p no:cacheprovider`
EXIT_CODE: 0
Output Summary: 25 passed, 0 failed.

## Acceptance

The named tests exist and pass, with a recording fake model client (`FakeCategorizerLlm`), `InMemoryCredentialStore`, and the real `CategorizationRepository` on `create_memory_database(build_registry())`:

- `test_judge_payload_carries_only_description_and_merchant`: the eligibility handle comes from the real item source over a stored synthetic order; the decoded user message has exactly the key `groups`, one group with exactly `merchant`, `children`, and `items`, an empty `children` list, and one item with exactly `item_id` and `description`; the message content holds none of the order identifier, order date, unit price, line total, quantity, or transaction key.
- `test_answered_request_records_one_finished_run`: `cost_summary` reports one run with status `completed`, 120 input and 30 output tokens, request count 1, and the cost `compute_cost` gives for the synthetic price table (0.00081).
- `test_absent_claude_key_sends_nothing`, parametrized over an absent key, an unavailable credential store, and an empty key: zero client calls, zero factory calls, zero runs, the low-confidence result.
- `test_llm_failure_yields_low_confidence_without_raising`: one run finished with status `service_unavailable` and zero usage; one `warning` record that holds neither the description nor the API key.
- `test_missing_or_mismatched_eligibility_sends_nothing`, parametrized over `None`, a foreign object, a handle whose description differs, and a handle whose merchant differs: zero client calls, zero runs, and no accessor call.
- `test_valid_reply_maps_to_judgment_result`, parametrized: classification, generic name, and low-confidence flag carried.
- `test_malformed_reply_is_low_confidence_with_review_flag`, parametrized over a reply that is not JSON, one with no result for the request's item, and one with a classification outside the two classes.

Six further tests cover the response schema, the request model and schema, other malformed document shapes, the reading of the `low_confidence` member, and construction that calls no accessor.

## Notes (executor decisions inside the task text)

- Review flag: `JudgmentResult` (P1-T1) has no flags member. A low-confidence result is `low_confidence=True`, which `line_analysis.py` (P1-T9) stores as the review flag and the `low_confidence` flag on the line.
- Fallback class: the task text does not state the classification of a fallback result. The fallback is `necessary` with `low_confidence=True`, so that a line without a judgment is valued at the price paid and no discretionary spend is reported without evidence; the analysis does not cache a low-confidence judgment, so a later run asks again.
- Reply schema: the grocery response-schema factory requires `item_id`, `classification` (enum of the two classes), `generic_name` (an empty string means none), and `low_confidence`. A `low_confidence` member other than JSON `false` is read as low confidence.
- A failed request records the cost that `compute_cost` gives for zero usage (0 for a priced model).
- The request is built before the run is started, so a builder defect leaves no unfinished run.
