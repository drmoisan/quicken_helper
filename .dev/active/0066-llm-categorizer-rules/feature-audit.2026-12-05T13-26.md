# Feature Audit: LLM Categorizer and Learned Rules (#66)

---

**Audit Date:** 2026-12-05
**Feature Folder:** `.dev/active/0066-llm-categorizer-rules`
**Base Branch:** `origin/epic/all-in-one-helper-integration`
**Head Branch:** `feature/llm-categorizer-rules-66-exec`
**Work Mode:** `full-feature`
**Audit Type:** Acceptance review of the first reviewed head (epic #62 child 5, fast mode, `child_ci: integration_only`)

---

## Scope and Baseline

- **Base branch:** `origin/epic/all-in-one-helper-integration` at `2ce2fb6e4486ac82b6dbc0833969aa880a40643d`
- **Head branch/commit:** `feature/llm-categorizer-rules-66-exec` (commit `ab19457ea84f71ec50677e4ba57713d85ad68c2b`; no pull request and no workflow run)
- **Merge base:** `2ce2fb6e4486ac82b6dbc0833969aa880a40643d`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-05 13:14:46 UTC for head `ab19457` and merge base `2ce2fb6`; current) and `git diff 2ce2fb6...ab19457` (168 files)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `evidence/baseline/*`; `evidence/qa-gates/final-qc-python-static.2026-12-05T12-59.md`, `final-qc-typescript-static.2026-12-05T12-59.md`, `final-qc-pytest.2026-12-05T13-00.md`, `final-qc-jest.2026-12-05T13-03.md`, `coverage-per-file.2026-12-05T13-06.md`, `scope-check.2026-12-05T13-06.md`, `privacy-scan.2026-12-05T13-06.md`, `privacy-scan.2026-12-05T13-12.md`, `self-review.2026-12-05T13-09.md`; `evidence/other/ac-verification.2026-12-05T13-06.md`, `upstream-reconciliation.2026-12-05T09-15.md`, `deviation-test-split.2026-12-05T12-54.md`, `httpx2-mocktransport.2026-12-05T10-23.md`
  - Additional evidence: reviewer static toolchain runs on the head (all exit 0); reviewer re-read of both coverage files; reviewer privacy scans in range mode `2ce2fb6` to `ab19457` and in tree mode (EXIT 0, all rules 0); reviewer `grep` location of the named acceptance tests; direct inspection of the production modules of the run path
- **Feature folder used:** `.dev/active/0066-llm-categorizer-rules`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (S-1 to S-41, numbered in source order) and `user-story.md` `## Acceptance Criteria` (U-1 to U-12)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources.
- **Scope note:** Three criteria (S-29, S-39, S-41) include a part that only a CI job proves (the PostgreSQL integration lane, `Desktop packaging smoke`, `Privacy scan` with owner patterns). No workflow run exists for this child; those parts are pending integration CI and non-blocking under `child_ci: integration_only`. The reviewer did not re-run the test suites (a launcher selection run returned a queue timeout); test results are read from the final-QC artifacts, which the coverage-file freshness check ties to the reviewed head. Two test-file names differ from the names in the criteria under recorded deviations (`test_categorization_pipeline.py` and `test_categorization_pipeline_cache.py` for `test_pipeline.py`; `test_sidecar_handlers_categorize_rules.py` for part of `test_sidecar_handlers_categorize.py`); the named behaviors are evaluated against the tests at their actual paths.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0066-llm-categorizer-rules/spec.md` — S-1 to S-41
- `.dev/active/0066-llm-categorizer-rules/user-story.md` — U-1 to U-12

### From spec.md

1. S-1: precedence follows D5; no model call for manual and rule decisions.
2. S-2: date rules consume the LLM attributes (category outcome, review outcome, no decision).
3. S-3: a correction or rule with an absent category is not applied.
4. S-4: exclusion follows D6; no excluded item reaches the model.
5. S-5: refund inherits the returned item's category; `refund_unresolved` otherwise.
6. S-6: `EligibleItem` is constructed only by the exclusion function.
7. S-7: low-confidence flagging uses the configured threshold (strictly below).
8. S-8: response validation follows D2.
9. S-9: allowlist test over the serialized request with sentinels.
10. S-10: failure test per forbidden key; nothing is sent.
11. S-11: `hypothesis` property test of the allowlist.
12. S-12: wire-level test over the HTTP body when `httpx2.MockTransport` is available.
13. S-13: children context at the purchase date; unborn child omitted.
14. S-14: settings defaults and validation.
15. S-15: a non-default model ID reaches the SDK call.
16. S-16: request shape follows D2 and D3.
17. S-17: chunking and SDK client construction from settings.
18. S-18: error-to-status mapping follows D4.
19. S-19: `max_tokens` split and `output_truncated`.
20. S-20: missing API key.
21. S-21: log records hold neither request content nor the key.
22. S-22: cost follows D1.
23. S-23: usage and cost per run and in total.
24. S-24: cache key follows E8 and D9.
25. S-25: children-context hash refinement.
26. S-26: normalization.
27. S-27: corrections become learned rules.
28. S-28: correction validation.
29. S-29: storage follows D13, including the integration-marked PostgreSQL test in CI.
30. S-30: handshake lists the six methods; protocol `1.0`.
31. S-31: `categorize.run` through `TaskRunner` with progress and cancellation.
32. S-32: schemas and examples per method; no existing contract changes meaning.
33. S-33: TypeScript method types and fixtures.
34. S-34: cost values are decimal strings or `null`.
35. S-35: handler and reader modules; `payloads.py` does not grow.
36. S-36: learned-rules list.
37. S-37: cost display.
38. S-38: Categorize view mounted; no layer violation.
39. S-39: dependency, lock check, adapter import at start, `Desktop packaging smoke`.
40. S-40: reusable surface follows D16.
41. S-41: per-file coverage, clean toolchains, `Privacy scan`, no network, temporary files, or waits.

### From user-story.md

1. U-1: each eligible item gets a category of the active definition or a review flag; no invented or default category.
2. U-2: a corrected item keeps its category; a learned rule applies without a request.
3. U-3: learned rules can be listed and deleted; a deleted rule no longer applies.
4. U-4: transfers and income are never sent; a refund inherits or is flagged.
5. U-5: date rules take precedence over the model category.
6. U-6: only low-confidence, date-rule review, and undecided items are flagged; the threshold is a setting.
7. U-7: requests hold only the permitted fields; a test fails otherwise.
8. U-8: a clear status without a key or on provider failure; results kept; no prompt or crash.
9. U-9: exact decimal cost per run and in total; unpriced runs shown.
10. U-10: model identifier and prices are settings with researched defaults.
11. U-11: a definition edit invalidates cached decisions.
12. U-12: methods available through the sidecar; protocol `1.0`.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| S-1 | Precedence D5 | PASS | `tests/categorization/test_categorization_pipeline.py::test_each_higher_step_wins_over_every_lower_step`; `pipeline.py` `_deterministic` runs before the cache and resolver | `final-qc-pytest.2026-12-05T13-00.md` (2990 passed) | Test file renamed under a recorded deviation |
| S-2 | Date rules consume LLM attributes | PASS | `test_date_rule_review_keeps_the_llm_category_and_flags_the_item`, `test_llm_category_is_used_when_no_date_rule_applies`, `test_cached_attributes_feed_the_date_rules`; `pipeline.py` `_apply_date_rules` | same | |
| S-3 | Absent category skipped | PASS | `test_correction_and_rule_with_absent_category_are_skipped_with_a_warning` | same | |
| S-4 | Exclusion D6 | PASS | `tests/categorization/test_exclusion.py` (transfer, split transfer, income set, positive inflow, linked refund); `test_excluded_items_never_reach_the_model` | same | In the sidecar wiring the income set is always empty (code review, Minor); the function and the pipeline behave as specified when the set is supplied |
| S-5 | Refund inheritance | PASS | `test_refund_inherits_the_category_of_its_returned_item`, `test_refund_without_a_returned_category_is_flagged_unresolved` | same | |
| S-6 | `EligibleItem` construction | PASS | `test_direct_eligible_item_construction_raises`; `test_request_group_rejects_an_item_that_is_not_eligible`; `exclusion.py` construction token | same | |
| S-7 | Low-confidence threshold | PASS | `test_low_confidence_is_flagged_strictly_below_the_threshold`; `pipeline.py` strict `<` comparison | same | |
| S-8 | Response validation D2 | PASS | `tests/categorization/test_response_parser.py`; `response_parser.py` returns category `None` with a flag reason, never a default | same | |
| S-9 | Allowlist test | PASS | `test_boundary.py::test_request_holds_only_allowlisted_key_paths_and_no_sentinel` | same | |
| S-10 | Failure test | PASS | `test_forbidden_key_raises_naming_the_key_and_sends_nothing`, `test_value_form_violation_raises_and_sends_nothing` | same | |
| S-11 | Property test | PASS | `test_generated_orders_and_profiles_stay_within_the_allowlist` (`hypothesis`) | same | |
| S-12 | Wire-level test | PASS | `test_anthropic_adapter.py::test_http_body_holds_only_the_allowlisted_key_paths` over `httpx2.MockTransport`; `httpx2-mocktransport.2026-12-05T10-23.md` | same | |
| S-13 | Children context | PASS | `test_request_builder.py::test_children_context_uses_ages_at_the_purchase_date`; the builder serializes `label`, `age`, `gender` only | same | |
| S-14 | Settings defaults and validation | PASS | `tests/categorization/test_settings.py`; `settings.py` defaults equal the spec tables | same | Key name `model` (merged upstream name); `null` selects `claude-fable-5-2` |
| S-15 | Model ID from settings | PASS | `test_non_default_model_id_reaches_the_call_unchanged` | same | |
| S-16 | Request shape D2, D3 | PASS | `test_request_shape_follows_settings_and_the_active_definition`, `test_system_block_one_carries_ephemeral_cache_control_with_settings_ttl`; the guard rejects any top-level key outside the five permitted | same | |
| S-17 | Chunking; client construction | PASS | `test_service.py::test_five_items_at_size_two_make_three_ordered_calls`; `test_client_is_built_with_retries_and_timeout_from_settings` | same | |
| S-18 | Error-to-status D4 | PASS | `test_sdk_error_maps_to_the_run_status` (one case per row and HTTP 402); `test_failure_stops_requests_and_keeps_earlier_results` | same | |
| S-19 | `max_tokens` split | PASS | `test_max_tokens_splits_the_chunk_and_flags_a_half_cut_off_again` and the odd-chunk and single-item tests | same | |
| S-20 | Missing API key | PASS | `test_missing_key_applies_deterministic_steps_and_sends_nothing`, `test_empty_key_is_treated_as_missing` | same | |
| S-21 | Logs hold no content or key | PASS | `test_run_logs_hold_neither_request_content_nor_the_key`; reviewer read of every `logger` call in the new modules | same | |
| S-22 | Cost D1 | PASS | `tests/categorization/test_costing.py` including the `hypothesis` sum test | same | |
| S-23 | Usage and cost per run and total | PASS | `test_repository.py::test_run_cost_reads_back_equal_as_decimal`; `test_sidecar_handlers_categorize_rules.py::test_cost_summary_lists_runs_newest_first_with_total`, `test_cost_summary_counts_unpriced_runs` | same | Handler tests are in the `_rules` module (recorded deviation) |
| S-24 | Cache key E8, D9 | PASS | `test_categorization_pipeline_cache.py::test_cache_hit_with_matching_hash_makes_no_call`, `test_definition_version_change_requests_the_item_again` | same | |
| S-25 | Children-context refinement | PASS | `test_hash_mismatch_requests_the_item_again_and_replaces_the_entry` | same | |
| S-26 | Normalization | PASS | `tests/categorization/test_normalize.py` | same | |
| S-27 | Corrections become learned rules | PASS | `test_repository.py` rule tests; `test_correction_creates_rule_that_later_run_applies`, `test_rules_delete_removes_the_rule_and_keeps_the_correction` | same | |
| S-28 | Correction validation | PASS | `test_correction_rejections_are_invalid_params`; unknown `rule_id` is -32602 | same | |
| S-29 | Storage D13 | UNVERIFIED | Local part verified: migrations registered in `storage/catalog.py`; SQLite round trips in `test_repository.py`; `test_storage_catalog.py`. The integration-marked `test_postgres_round_trip_of_every_table` has not run | `final-qc-pytest.2026-12-05T13-00.md` (integration lane excluded) | Pending integration CI; non-blocking under `child_ci: integration_only`; stays unchecked |
| S-30 | Handshake methods; protocol `1.0` | PASS | `test_sidecar_dispatcher.py::test_handshake_lists_categorize_methods`; `dispatcher.py` merges `CATEGORIZE_HANDLERS` | same | |
| S-31 | `categorize.run` through `TaskRunner` | PASS | `test_run_reports_progress_and_finished_result`, `test_run_cancelled_between_requests_keeps_earlier_results` | same | |
| S-32 | Schemas and examples | PASS | six method schemas and 13 examples; `test_contract_completeness`, `test_dispatcher_messages_validate`. Existing contracts change by addition: seven settings properties and four `$defs` in `common.schema.json`, six names in the handshake example | same | The `settings.get` result now requires the nine `categorization` keys that the sidecar always emits |
| S-33 | TypeScript side | PASS | `v1-methods.ts` method map; `protocol-v1.contract.test.ts` with `categorize-fixtures.ts`; tsc exit 0 (reviewer run) | `final-qc-jest.2026-12-05T13-03.md` (739 passed); `npm run typecheck` | |
| S-34 | Decimal strings or `null` | PASS | `test_serialize_cost_gives_positional_text`, `test_serialize_cost_of_unpriced_run_is_null`; schemas reference the `decimal` pattern | `final-qc-pytest` | |
| S-35 | Handler and reader modules; `payloads.py` does not grow | PASS | `handlers_categorize.py`, `payloads_categorize.py`; `quicken_helper/sidecar/payloads.py` is not in `git diff --name-status 2ce2fb6...ab19457` | `git diff --name-status` | |
| S-36 | Learned-rules list | PASS | `LearnedRulesList.test.tsx` (render, delete and refresh, error message) | `final-qc-jest` | |
| S-37 | Cost display | PASS | `CostSummary.test.tsx`; `categorizeSourceScan.test.ts`; `CostSummary.tsx` renders the strings verbatim | same | |
| S-38 | View mounted; no layer violation | PASS | `app.test.tsx` ("renders the Categorize view with a fake client"); `npm run lint:arch` 0 violations (reviewer run) | `final-qc-jest`; `npm run lint:arch` | |
| S-39 | Dependency, lock, start import, packaging smoke | UNVERIFIED | Local part verified: `pyproject.toml` declares `anthropic = "^2.16.0"`; `poetry check --lock` exit 0 (reviewer run); `sidecar/context.py` imports the adapter at module level and `test_entry_module_import_chain_loads_anthropic_adapter` passes. `Desktop packaging smoke` has not run | `env -u VIRTUAL_ENV poetry check --lock` | Pending integration CI; non-blocking; stays unchecked. The import is in `context.py`, which the entry module imports, instead of in `__main__.py` itself |
| S-40 | Reusable surface D16 | PASS | `test_non_default_instructions_and_schema_stay_within_the_guard` | `final-qc-pytest` | |
| S-41 | Per-file coverage, toolchains, `Privacy scan`, test hygiene | UNVERIFIED | Local part verified: 24 Python and 6 TypeScript changed production files at 100% / 100% (reviewer re-read); both static toolchains exit 0 on the head (reviewer runs); privacy range and tree scans exit 0 (reviewer runs); 0 network, temporary-file, or wait uses in added lines. The CI job `Privacy scan` with owner patterns has not run | reviewer commands in `policy-audit.2026-12-05T13-26.md` Appendix B | Pending integration CI; non-blocking; stays unchecked |
| U-1 | Category of the definition or a flag | PASS | S-1, S-8; `test_resolver_flag_reason_leaves_the_item_undecided` | `final-qc-pytest` | |
| U-2 | Correction kept; rule without a request | PASS | S-1, S-27 | same | |
| U-3 | List and delete rules | PASS | S-27, S-36 | `final-qc-pytest`, `final-qc-jest` | |
| U-4 | Transfers, income, refunds | PASS | S-4, S-5 | `final-qc-pytest` | Income is excluded in the application by the positive-amount rule; the income-category rule needs a category list that the session does not hold (code review, Minor) |
| U-5 | Date rules take precedence | PASS | S-1, S-2 | same | |
| U-6 | Flagging and threshold setting | PASS | S-7; `test_non_default_threshold_and_price_table_load_unchanged` | same | |
| U-7 | Request data boundary | PASS | S-9 to S-12 | same | |
| U-8 | Clear status on failures | PASS | S-18, S-20; `test_run_without_api_key_reports_status_and_sends_nothing` | same | A later run without `transaction_ids` does not select the flagged items again (code review, Major, non-blocking; spec field rule) |
| U-9 | Exact cost display | PASS | S-23, S-37 | `final-qc-pytest`, `final-qc-jest` | |
| U-10 | Model and prices are settings | PASS | S-14, S-15 | `final-qc-pytest` | |
| U-11 | Definition edit invalidates the cache | PASS | S-24 | same | |
| U-12 | Methods available; protocol `1.0` | PASS | S-30, S-32, S-33 | `final-qc-pytest`, `final-qc-jest` | |

---

## Summary

**Overall Feature Readiness:** READY

**Criteria summary:**
- **PASS:** 50 criteria
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 3 criteria (S-29, S-39, S-41; the CI part of each is pending integration CI and non-blocking under `child_ci: integration_only`; the local part of each is verified)
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. S-29: the PostgreSQL round trip of the five categorization tables runs in the CI integration lane only.
2. S-39: `Desktop packaging smoke` has not built the frozen sidecar with `anthropic`.
3. S-41: the CI job `Privacy scan` with owner patterns has not run.

**Recommended follow-up verification steps:**

1. On the integration branch, confirm the PostgreSQL integration lane, `Desktop packaging smoke`, `Privacy scan`, and `CI Required Gate`; then check off S-29, S-39, and S-41.
2. Decide the run-selection question of the code review (items with a stored `run_stopped` result are not selected by a run without `transaction_ids`) before child 6 builds the run action.
3. Add the `categorization` package and the Categorize view to `CLAUDE.md` and `docs/README.md`, and check the Definition of Done item "Docs updated".

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files.
- Criteria evaluated as **UNVERIFIED** stay unchecked with the reason recorded above.

No item is newly checked off by this review. The 50 items evaluated as PASS were already checked by the executor and are confirmed at `ab19457`. S-29, S-39, and S-41 are unchecked in `spec.md` and stay unchecked. No source file was edited by this review.

The Definition of Done and Seeded Test Conditions checkboxes of `spec.md` are outside `## Acceptance Criteria`. Two Definition of Done items are unchecked: "Behavior matches acceptance criteria in all documented environments" (pending integration CI) and "Docs updated" (no documentation change on the branch; see the policy audit, section 8).

### AC Status Summary

- Source: `.dev/active/0066-llm-categorizer-rules/spec.md`, `.dev/active/0066-llm-categorizer-rules/user-story.md`
- Total AC items: 53
- Checked off (delivered): 50
- Remaining (unchecked): 3
- Items remaining: S-29 "Storage follows D13 ... an integration-marked PostgreSQL test runs in CI only (pending integration CI)"; S-39 "`pyproject.toml` declares `anthropic = \"^2.16.0\"` ... `Desktop packaging smoke` handshake succeeds with the frozen import (pending integration CI)"; S-41 "Every production file added or modified ... the CI job `Privacy scan` passes (pending integration CI) ..."

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0066-llm-categorizer-rules/spec.md` | 41 | 38 | 3 | Checkbox-backed; S-29, S-39, S-41 pending integration CI |
| `.dev/active/0066-llm-categorizer-rules/user-story.md` | 12 | 12 | 0 | Checkbox-backed; confirmed at `ab19457` |
