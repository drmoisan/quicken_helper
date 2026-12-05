# Acceptance criteria verification (issue 67)

Timestamp: 2026-12-05T00-41
Command: per-AC walk of spec.md and user-story.md against the plan's `## Acceptance Traceability` table and the final-QC evidence
EXIT_CODE: 0
Head: 12245a3e73d4a7997d67edee416813fc097cbe01
Output Summary: spec.md 51 ACs, 49 checked, 2 unchecked (AC-48 and AC-51, pending integration CI); user-story.md 15 items under US-1 to US-6, 13 checked, 2 unchecked (they cite AC-48 and AC-51). The full test runs cited below are final-qc-pytest.2026-12-05T00-32.md (2230 passed, 0 failed) and final-qc-jest.2026-12-05T00-33.md (674 passed, 0 failed).

## Spec acceptance criteria

| AC | Status | Evidence |
|---|---|---|
| AC-1 | PASS, checked | `test_shipped_default_loads` (82 categories, 18 groups, zero issues); task-check.P1-T2; final-qc-pytest |
| AC-2 | PASS, checked | `test_package_data_matches_epic_input`; task-check.P1-T3; final-qc-pytest |
| AC-3 | PASS, checked | `test_preparse_code_positive`, `test_preparse_code_negative`; final-qc-pytest |
| AC-4 | PASS, checked | `test_size_limit_boundary`; final-qc-pytest |
| AC-5 | PASS, checked | `test_bom_crlf_and_stylesheet_load_clean`; final-qc-pytest |
| AC-6 | PASS, checked | `test_entity_and_doctype_forbidden`; final-qc-pytest |
| AC-7 | PASS, checked | `test_structural_code_positive`, `test_structural_code_negative`; final-qc-pytest |
| AC-8 | PASS, checked | `test_unknown_attribute_ignored`, `test_unknown_element_rejected`, `test_attribute_values_stripped_into_model`; final-qc-pytest |
| AC-9 | PASS, checked | `test_reference_resolution_matrix`, `test_unresolved_fragment_truncation`, `test_unresolved_reference_issue`; final-qc-pytest |
| AC-10 | PASS, checked | `test_group_prefix_normalized_match`, `test_group_prefix_mismatch`, `test_missing_date_rule_target`; final-qc-pytest |
| AC-11 | PASS, checked | `test_issues_collected_and_definition_none`; final-qc-pytest |
| AC-12 | PASS, checked | `test_serialize_round_trip_shipped_default`; final-qc-pytest |
| AC-13 | PASS, checked | `test_only_model_holds_category_names` over all four roots in the final run; final-qc-pytest |
| AC-14 | PASS, checked | `test_hash_shape`, `test_hash_invariant_under_formatting`; final-qc-pytest |
| AC-15 | PASS, checked | `test_hash_changes_with_content`, `test_serialized_definition_hash_equal`; final-qc-pytest |
| AC-16 | PASS, checked | `test_upgrade_creates_table_idempotently`, `test_migration_registry_entry`; final-qc-pytest |
| AC-17 | PASS, checked | `test_record_is_idempotent_by_hash`, `test_list_versions_newest_first`; final-qc-pytest |
| AC-18 | PASS, checked | `test_round_trip_preserves_fields`; `test_postgres_round_trip_preserves_fields` exists and is integration-marked (integration CI only); final-qc-pytest |
| AC-19 | PASS, checked | `test_w1_first_run_copies_shipped_default`; final-qc-pytest |
| AC-20 | PASS, checked | `test_w2_valid_reload_records_once`, `test_w2_reload_keeps_first_recorded_at`; final-qc-pytest |
| AC-21 | PASS, checked | `test_w3_invalid_reload_keeps_active`; final-qc-pytest |
| AC-22 | PASS, checked | `test_w4_history_fallback`; final-qc-pytest |
| AC-23 | PASS, checked | `test_w5_shipped_default_fallback`; final-qc-pytest |
| AC-24 | PASS, checked | `test_w6_io_failure_raises`, `test_list_versions_delegates`; final-qc-pytest |
| AC-25 | PASS, checked | `test_profile_path`, `test_absent_file_loads_empty_valid`, `test_invalid_file_loads_empty_with_issues`; final-qc-pytest |
| AC-26 | PASS, checked | `test_save_load_round_trip`, `test_save_writes_only_through_store` (exact bytes), `test_parse_uses_injected_clock`; final-qc-pytest |
| AC-27 | PASS, checked | `test_profile_code_positive`, `test_profile_code_negative`; final-qc-pytest |
| AC-28 | PASS, checked | `test_child_limit_boundary`, `test_celebration_limit_boundary`, `test_label_pattern`, `test_month_day_validity`; final-qc-pytest |
| AC-29 | PASS, checked | `test_age_boundaries`; final-qc-pytest |
| AC-30 | PASS, checked | `test_projection_sorted_and_omits_unborn`, `test_projection_key_set`; final-qc-pytest |
| AC-31 | PASS, checked | `test_boundary_matrix` (BM-1 to BM-50); final-qc-pytest |
| AC-32 | PASS, checked | `test_every_row_exercised`; final-qc-pytest |
| AC-33 | PASS, checked | `test_property_p1_determinism` to `test_property_p9_december_birthday_review`; final-qc-pytest |
| AC-34 | PASS, checked | `test_engine_is_pure`; final-qc-pytest |
| AC-35 | PASS, checked | `test_contract_completeness` (30 schema files on the integration base), `test_every_example_validates`; protocol-v1.contract.test.ts; final-qc-pytest, final-qc-jest |
| AC-36 | PASS, checked | `test_handshake_lists_sorted_d3_methods`, `METHOD_NAMES lists the twenty-five v1 methods` (the integration base already carried three methods from another child, as the plan's Mirror parity note anticipated); final-qc-pytest, final-qc-jest |
| AC-37 | PASS, checked | `test_categories_methods_busy_while_task_runs`; final-qc-pytest |
| AC-38 | PASS, checked | handler result-shape tests, `test_reload_invalid_returns_not_accepted`, `test_profile_set_invalid_names_first_path`, `test_definition_io_error_maps_to_io_error`, `test_profile_io_error_maps_to_io_error`; final-qc-pytest |
| AC-39 | PASS, checked | `test_services_constructed_once`, `test_handshake_and_shutdown_construct_no_category_services`; final-qc-pytest |
| AC-40 | PASS, checked | `test_only_binding_imports_child1_packages`, `test_open_category_services_with_fake_providers`; final-qc-pytest |
| AC-41 | PASS, checked | `DefinitionStatusPanel.test.tsx`, `SettingsView.test.tsx`; final-qc-jest |
| AC-42 | PASS, checked | `SettingsView.test.tsx` (reload accepted and rejected); final-qc-jest |
| AC-43 | PASS, checked | `FamilyProfileEditor.test.tsx`, `familyProfileForm.test.ts`; final-qc-jest |
| AC-44 | PASS, checked | `SettingsView.test.tsx` (-32602 path, -32003 message, -32007 busy without retry), `settingsState.test.ts`, `app.settings.test.tsx`, unchanged app tests passing; final-qc-jest |
| AC-45 | PASS, checked (this phase) | `npm run lint:arch` exit 0 (final-qc-typescript-static); `settingsProductionFiles` in `jest.config.cjs` lists the seven executable settings files |
| AC-46 | PASS, checked | `package:sidecar collects the categories package data`; never-edited diff empty (scope-check) |
| AC-47 | PASS, checked (this phase) | scope-check: no tmp_path, tmpdir, tempfile, time.sleep, setTimeout, or sqlite:/// in new tests; `database=None` 9 = `@settings` 9; `child-N` labels and invented dates |
| AC-48 | Local part PASS; unchecked (pending integration CI) | privacy-tree-scan.2026-12-05T00-38.md (all rules 0, stale=0); privacy-owner-scan.2026-12-05T00-38.md (pending owner run); no host path in schemas, examples, tests, or evidence (self-review row 29). Remaining: `Privacy scan` on the integration pull request into main. |
| AC-49 | PASS, checked (this phase) | coverage-per-file.2026-12-05T00-35.md: 27 PASS, no drop, no exclusion |
| AC-50 | PASS, checked (this phase) | scope-check.2026-12-05T00-35.md: every new file below 500 lines; payloads.py and config/file-size-baseline.json unchanged |
| AC-51 | Local part PASS; unchecked (pending integration CI) | final-qc-python-static, final-qc-pytest, final-qc-typescript-static, final-qc-jest (all exit 0). Remaining: `CI Required Gate` on the integration pull request into main. |

## User-story items

| Item | Status | Evidence |
|---|---|---|
| US-1 shipped default loads and matches by hash (AC-1, AC-2) | PASS, checked | AC-1, AC-2 rows |
| US-1 first run copies the shipped default (AC-19) | PASS, checked | AC-19 row |
| US-1 `--collect-data` packaging (AC-46) | PASS, checked | AC-46 row |
| US-2 every validation code tested (AC-3 to AC-11) | PASS, checked | AC-3 to AC-11 rows |
| US-2 keep-last-valid and fallbacks (AC-21 to AC-23) | PASS, checked | AC-21 to AC-23 rows |
| US-2 history by content hash (AC-14 to AC-17, AC-20) | PASS, checked | AC-14 to AC-17, AC-20 rows |
| US-3 profile storage and validation (AC-25 to AC-28) | PASS, checked | AC-25 to AC-28 rows |
| US-3 test data and privacy scanner (AC-47, AC-48) | Unchecked (pending integration CI) | AC-47 PASS; AC-48 local part PASS, CI part pending |
| US-4 boundary matrix and rows (AC-31, AC-32) | PASS, checked | AC-31, AC-32 rows |
| US-4 properties P1 to P9 (AC-33) | PASS, checked | AC-33 row |
| US-4 engine purity and name literals (AC-13, AC-34) | PASS, checked | AC-13, AC-34 rows |
| US-5 content hash and LLM projection (AC-29, AC-30) | PASS, checked | AC-29, AC-30 rows |
| US-5 binding and lazy services (AC-39, AC-40) | PASS, checked | AC-39, AC-40 rows |
| US-6 additive sidecar methods (AC-35 to AC-38) | PASS, checked | AC-35 to AC-38 rows |
| US-6 settings panel behavior (AC-41 to AC-45) | PASS, checked (this phase) | AC-41 to AC-45 rows |
| US-6 coverage, toolchains, and CI (AC-49 to AC-51) | Unchecked (pending integration CI) | AC-49, AC-50 PASS; AC-51 local part PASS, CI part pending |

### Acceptance Criteria Status
- Source: .dev/active/0067-category-configuration/spec.md, .dev/active/0067-category-configuration/user-story.md
- Total AC items: 66 (spec 51, user story 15)
- Checked off (delivered): 62 (spec 49, user story 13)
- Remaining (unchecked): 4
- Items remaining: spec AC-48 (privacy scanner, pending integration CI), spec AC-51 (toolchains and `CI Required Gate`, pending integration CI), user story US-3 item citing AC-47 and AC-48, user story US-6 item citing AC-49 to AC-51
