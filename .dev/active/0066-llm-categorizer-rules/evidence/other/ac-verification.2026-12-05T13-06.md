# Acceptance Criteria Verification - Issue 66 [P6-T6]

Timestamp: 2026-12-05T13-06
Command: per-criterion review of the named tests and artifacts; the tests ran in the final pytest gate (2990 passed, 0 failed, `final-qc-pytest.2026-12-05T13-00.md`) and the final Jest gate (739 passed, 0 failed, `final-qc-jest.2026-12-05T13-03.md`); checkbox counts read with `grep -c` under `## Acceptance Criteria` of each source file
EXIT_CODE: 0
Output Summary: 53 criteria (S-1 to S-41 in document order of `spec.md` `## Acceptance Criteria`; U-1 to U-12 in document order of `user-story.md`). 50 PASS and checked in their source file (38 in `spec.md`, 12 in `user-story.md`). S-29, S-39, and S-41 stay unchecked, each `(pending integration CI)`; their local parts pass. No FAIL. S-35 was checked in this task after the scope check; the other 49 boxes were checked by the task that delivered them and are confirmed here against the final gates.

Test paths are relative to `tests/`. The spec names `tests/categorization/test_pipeline.py`; the tests are in `categorization/test_categorization_pipeline.py` and `categorization/test_categorization_pipeline_cache.py` under the base-name rule of the plan. The correction, rule, and cost handler tests that the spec cites in `sidecar/test_sidecar_handlers_categorize.py` are in `sidecar/test_sidecar_handlers_categorize_rules.py` (`deviation-test-split.2026-12-05T12-54.md`).

## spec.md

| AC | Status | Test or artifact |
|---|---|---|
| S-1 precedence D5 | PASS | `categorization/test_categorization_pipeline.py::test_each_higher_step_wins_over_every_lower_step` (parametrized; no fake call for manual and rule decisions) |
| S-2 date rules consume LLM attributes | PASS | `test_each_higher_step_wins_over_every_lower_step`, `test_date_rule_review_keeps_the_llm_category_and_flags_the_item`, `test_llm_category_is_used_when_no_date_rule_applies`; `categorization/test_categorization_pipeline_cache.py::test_cached_attributes_feed_the_date_rules` |
| S-3 absent category skipped | PASS | `test_correction_and_rule_with_absent_category_are_skipped_with_a_warning` |
| S-4 exclusion D6 | PASS | `categorization/test_exclusion.py` (`test_bracketed_transfer_on_the_transaction_is_excluded`, `test_transfer_on_a_split_is_excluded`, `test_income_category_is_excluded`, `test_positive_non_refund_inflow_is_excluded_as_income`, `test_linked_refund_is_a_refund_item`); `test_excluded_items_never_reach_the_model` |
| S-5 refund inheritance and `refund_unresolved` | PASS | `test_refund_inherits_the_category_of_its_returned_item`, `test_refund_without_a_returned_category_is_flagged_unresolved`, `test_refund_of_an_undecided_item_in_the_same_call_is_unresolved` |
| S-6 `EligibleItem` construction | PASS | `categorization/test_exclusion.py::test_direct_eligible_item_construction_raises`; `categorization/test_request_builder.py::test_request_group_rejects_an_item_that_is_not_eligible` |
| S-7 low-confidence threshold | PASS | `test_low_confidence_is_flagged_strictly_below_the_threshold` (below, equal, above); `test_date_rule_category_below_threshold_is_not_flagged_low_confidence` |
| S-8 response validation D2 | PASS | `categorization/test_response_parser.py` (`test_category_is_mapped_case_insensitively_to_the_canonical_name`, `test_invalid_member_flags_only_the_affected_item`, `test_unknown_and_missing_item_ids_flag_the_item_without_a_result`, `test_unparseable_document_flags_every_item`, `test_refusal_flags_every_item_as_refusal`, `test_targeted_child_outside_request_labels_flags_invalid_response`) |
| S-9 allowlist test | PASS | `categorization/test_boundary.py::test_request_holds_only_allowlisted_key_paths_and_no_sentinel` |
| S-10 failure test | PASS | `test_forbidden_key_raises_naming_the_key_and_sends_nothing`, `test_value_form_violation_raises_and_sends_nothing` |
| S-11 property test | PASS | `test_generated_orders_and_profiles_stay_within_the_allowlist` (`hypothesis`) |
| S-12 wire-level test | PASS | `categorization/test_anthropic_adapter.py::test_http_body_holds_only_the_allowlisted_key_paths`; `httpx2-mocktransport.2026-12-05T10-23.md` (outcome PRESENT) |
| S-13 children context | PASS | `categorization/test_request_builder.py::test_children_context_uses_ages_at_the_purchase_date` |
| S-14 settings defaults and validation | PASS | `categorization/test_settings.py` (`test_default_model_is_claude_fable`, `test_default_price_table_strings`, `test_scalar_defaults`, `test_invalid_value_is_rejected_on_load`, `test_range_boundaries_are_accepted`, `test_non_default_threshold_and_price_table_load_unchanged`) |
| S-15 model ID from settings | PASS | `test_non_default_model_id_reaches_the_call_unchanged` |
| S-16 request shape D2, D3 | PASS | `test_request_shape_follows_settings_and_the_active_definition`, `test_system_block_one_carries_ephemeral_cache_control_with_settings_ttl` |
| S-17 chunking | PASS | `categorization/test_service.py::test_five_items_at_size_two_make_three_ordered_calls`, `test_client_is_built_once_from_the_key_and_the_settings`; `test_anthropic_adapter.py::test_client_is_built_with_retries_and_timeout_from_settings` |
| S-18 error-to-status D4 | PASS | `test_anthropic_adapter.py::test_sdk_error_maps_to_the_run_status` (one case per D4 row and HTTP 402); `test_service.py::test_failure_stops_requests_and_keeps_earlier_results` |
| S-19 `max_tokens` split | PASS | `test_max_tokens_splits_the_chunk_and_flags_a_half_cut_off_again`, `test_max_tokens_split_of_an_odd_chunk_sends_the_larger_half_first`, `test_max_tokens_on_a_single_item_is_flagged_without_another_call` |
| S-20 missing API key | PASS | `test_missing_key_applies_deterministic_steps_and_sends_nothing`, `test_empty_key_is_treated_as_missing` |
| S-21 logs hold no content or key | PASS | `test_run_logs_hold_neither_request_content_nor_the_key`; `test_anthropic_adapter.py::test_bad_request_logs_request_id_at_error_without_content` |
| S-22 cost D1 | PASS | `categorization/test_costing.py` (`test_compute_cost_is_the_exact_decimal_formula`, `test_compute_cost_charges_unsplit_writes_at_the_ttl_price`, `test_compute_cost_is_none_for_a_model_absent_from_the_table`, `test_cost_equals_the_sum_of_its_terms`) |
| S-23 usage and cost per run and total | PASS | `categorization/test_repository.py::test_run_cost_reads_back_equal_as_decimal`, `test_cost_summary_totals_cover_every_finished_run`; `sidecar/test_sidecar_handlers_categorize_rules.py::test_cost_summary_lists_runs_newest_first_with_total`, `test_cost_summary_counts_unpriced_runs`; `categorization/test_service_selection.py::test_run_record_sums_usage_and_cost_over_requests` |
| S-24 cache key E8, D9 | PASS | `test_categorization_pipeline_cache.py::test_cache_hit_with_matching_hash_makes_no_call`, `test_definition_version_change_requests_the_item_again` |
| S-25 children-context refinement | PASS | `test_cache_hit_with_matching_hash_makes_no_call`, `test_hash_mismatch_requests_the_item_again_and_replaces_the_entry` |
| S-26 normalization | PASS | `categorization/test_normalize.py` (`test_normalize_key_applies_nfkc_casefold_collapse_and_strip`, `test_normalize_key_is_idempotent`, `test_learned_rule_key_and_cache_key_equal_normalize_key`) |
| S-27 corrections become learned rules | PASS | `test_repository.py::test_correction_creates_a_rule_with_normalized_keys`, `test_second_correction_replaces_the_correction_and_the_rule`, `test_rule_deletion_keeps_the_correction`; `test_sidecar_handlers_categorize_rules.py::test_correction_creates_rule_that_later_run_applies`, `test_second_correction_replaces_the_rule_of_the_same_keys`, `test_rules_delete_removes_the_rule_and_keeps_the_correction` |
| S-28 correction validation | PASS | `test_sidecar_handlers_categorize_rules.py::test_correction_rejections_are_invalid_params`, `test_rules_delete_removes_the_rule_and_keeps_the_correction` (unknown `rule_id` is -32602) |
| S-29 storage D13 | PENDING (pending integration CI), unchecked | Local part passes: `test_repository.py::test_registry_builder_creates_the_five_tables` and the round-trip tests; `tests/storage/test_storage_catalog.py`. The integration-marked `test_postgres_round_trip_of_every_table` runs in CI only. |
| S-30 handshake methods | PASS | `sidecar/test_sidecar_dispatcher.py::test_handshake_lists_categorize_methods` |
| S-31 `categorize.run` through the task runner | PASS | `sidecar/test_sidecar_handlers_categorize.py::test_run_reports_progress_and_finished_result`, `test_run_cancelled_between_requests_keeps_earlier_results` |
| S-32 schemas and examples | PASS | `sidecar/test_sidecar_contract.py::test_contract_completeness`, `test_dispatcher_messages_validate`; `scope-check.2026-12-05T13-06.md` (no existing method schema or example changed except the handshake example and the settings registration points) |
| S-33 TypeScript side | PASS | `desktop/contracts/protocol-v1.contract.test.ts` (one fixture per method, from `categorize-fixtures.ts`); `desktop/shared/protocol/v1-methods.test.ts`; tsc 0 errors (`final-qc-typescript-static.2026-12-05T12-59.md`) |
| S-34 decimal strings or `null` | PASS | `sidecar/test_sidecar_payloads_categorize.py::test_serialize_cost_gives_positional_text`, `test_serialize_cost_of_unpriced_run_is_null`; schemas validated by `test_contract_completeness` |
| S-35 handler and reader modules; `payloads.py` does not grow | PASS (checked in this task) | `scope-check.2026-12-05T13-06.md`: `quicken_helper/sidecar/payloads.py` 489 logical lines at BASE and 489 now; handlers in `handlers_categorize.py`, readers in `payloads_categorize.py` |
| S-36 learned-rules list | PASS | `desktop/renderer/categorize/LearnedRulesList.test.tsx` ("renders each learned rule", "delete calls deleteRule and refreshes the list", "shows an error and keeps the rules when a delete fails"); `categorizeApi.test.ts` |
| S-37 cost display | PASS | `desktop/renderer/categorize/CostSummary.test.tsx` ("renders run and total cost strings verbatim", "renders Unpriced for a null cost"); `categorizeSourceScan.test.ts` ("converts no cost value to a number and applies no arithmetic to one") |
| S-38 view mounted; no layer violation | PASS | `desktop/renderer/app.test.tsx` ("renders the Categorize view with a fake client"); `npm run lint:arch` 0 violations (`final-qc-typescript-static.2026-12-05T12-59.md`) |
| S-39 dependency, lock, start import | PENDING (pending integration CI), unchecked | Local part passes: `poetry check --lock` exit 0 (`final-qc-python-static.2026-12-05T12-59.md`); `sidecar/test_sidecar_main.py::test_entry_module_import_chain_loads_anthropic_adapter`. The CI job `Desktop packaging smoke` has not run for this child. |
| S-40 reusable surface D16 | PASS | `test_request_builder.py::test_non_default_instructions_and_schema_stay_within_the_guard` |
| S-41 per-file coverage, toolchains, privacy | PENDING (pending integration CI), unchecked | Local part passes: `coverage-per-file.2026-12-05T13-06.md` (30 rows PASS), the pass 4 final-QC artifacts, `privacy-scan.2026-12-05T13-06.md` (three modes exit 0). The CI job `Privacy scan` has not run for this child. |

## user-story.md

| AC | Status | Test or artifact |
|---|---|---|
| U-1 category from the definition or a flag | PASS | `test_response_parser.py` (S-8 tests); `test_each_higher_step_wins_over_every_lower_step`; `test_resolver_flag_reason_leaves_the_item_undecided` |
| U-2 correction kept; learned rule without a request | PASS | `test_sidecar_handlers_categorize_rules.py::test_correction_creates_rule_that_later_run_applies`; `test_each_higher_step_wins_over_every_lower_step` |
| U-3 list and delete rules | PASS | `test_rules_delete_removes_the_rule_and_keeps_the_correction`; `LearnedRulesList.test.tsx` |
| U-4 transfers, income, refunds | PASS | `test_exclusion.py`; `test_excluded_items_never_reach_the_model`; `test_refund_inherits_the_category_of_its_returned_item`, `test_refund_without_a_returned_category_is_flagged_unresolved` |
| U-5 date rules take precedence | PASS | `test_each_higher_step_wins_over_every_lower_step`, `test_date_rule_review_keeps_the_llm_category_and_flags_the_item` |
| U-6 flagging and threshold setting | PASS | `test_low_confidence_is_flagged_strictly_below_the_threshold`; `test_settings.py::test_non_default_threshold_and_price_table_load_unchanged` |
| U-7 request data boundary | PASS | `test_boundary.py` (S-9 to S-11 tests); `test_http_body_holds_only_the_allowlisted_key_paths` |
| U-8 clear status on failures | PASS | `test_failure_stops_requests_and_keeps_earlier_results`, `test_missing_key_applies_deterministic_steps_and_sends_nothing`, `test_sdk_error_maps_to_the_run_status`; `test_sidecar_handlers_categorize.py::test_run_without_api_key_reports_status_and_sends_nothing` |
| U-9 exact cost display | PASS | `CostSummary.test.tsx`; `categorizeSourceScan.test.ts`; `test_cost_summary_counts_unpriced_runs` |
| U-10 model and prices are settings | PASS | `test_settings.py::test_configured_model_overrides_the_default`, `test_non_default_threshold_and_price_table_load_unchanged`; `test_non_default_model_id_reaches_the_call_unchanged` |
| U-11 definition edit invalidates the cache | PASS | `test_definition_version_change_requests_the_item_again` |
| U-12 methods available; protocol `1.0` | PASS | `test_handshake_lists_categorize_methods`; both contract tests |

## Other checkbox items of spec.md (outside `## Acceptance Criteria`)

| Item | Resolution | Evidence |
|---|---|---|
| Definition of Done: acceptance criteria documented and mapped | checked | this artifact |
| Definition of Done: behavior matches in all documented environments | left unchecked (pending integration CI) | verified on the local Windows host only; the Windows CI runner result comes from the integration pull request |
| Definition of Done: tests updated or added | checked | final pytest and Jest gates |
| Definition of Done: edge cases and error handling covered | checked | boundary, parser, adapter status, split, and invalid-params tests listed above |
| Definition of Done: docs updated (README, feature-folder links) | left unchecked | no plan task changes `README.md` or `docs/`; the feature folder holds the evidence. Reported to the orchestrator as an open item. |
| Definition of Done: telemetry or logging added | checked | module loggers in `service.py`, `anthropic_adapter.py`, `pipeline.py`, and `handlers_categorize.py`; `test_run_logs_hold_neither_request_content_nor_the_key`, `test_finish_without_a_provider_failure_is_logged_at_info`, `test_bad_request_logs_request_id_at_error_without_content` |
| Definition of Done: toolchain pass completed | checked | pass 4 final-QC artifacts (static 12-59, pytest 13-00, Jest 13-03) |
| Seeded: unit coverage of precedence, cache invalidation, learned rules, cost, data boundary | checked | S-1, S-24, S-25, S-27, S-22, S-9 to S-11 rows |
| Seeded: contract tests on both sides | checked | S-32, S-33 rows |
| Seeded: fake LLM scenarios (low confidence, missing key, rate limit, retry exhaustion) | checked | `test_low_confidence_is_flagged_strictly_below_the_threshold`; `test_missing_key_applies_deterministic_steps_and_sends_nothing`; `test_sdk_error_maps_to_the_run_status` cases `rate-limit-429` and `rate-limit-429-spend-limit` and `test_failure_stops_requests_and_keeps_earlier_results` (the status after the SDK has exhausted its retries); `test_client_is_built_with_retries_and_timeout_from_settings` |

## Acceptance Criteria Status

- Source: `.dev/active/0066-llm-categorizer-rules/spec.md`, `.dev/active/0066-llm-categorizer-rules/user-story.md`
- Total AC items: 53 (41 and 12)
- Checked off (delivered): 50 (38 and 12)
- Remaining (unchecked): 3
- Items remaining: S-29 (storage D13, PostgreSQL lane), S-39 (dependency and `Desktop packaging smoke`), S-41 (coverage, toolchains, and `Privacy scan` job); each pending integration CI
