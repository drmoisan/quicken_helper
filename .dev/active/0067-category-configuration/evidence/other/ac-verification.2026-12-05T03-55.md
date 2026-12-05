# Acceptance criteria verification (issue 67, remediation cycle 1)

Timestamp: 2026-12-05T03-55
Command: per-AC walk of spec.md and user-story.md against the test tree (each cited test name confirmed with a search for its definition under tests/) and the final-QC evidence of this cycle
EXIT_CODE: 0
Head: f7fee405abe26471c5c02fa403e7706477738851
Output Summary: spec.md 51 ACs, 49 checked, 2 unchecked (AC-48 and AC-51, pending integration CI); user-story.md 15 items, 13 checked, 2 unchecked (US-3 item 2 and US-6 item 3, pending integration CI). No checkbox changed state in this cycle. The full runs cited are final-qc-pytest.2026-12-05T03-36.md (2244 passed, 0 failed) and final-qc-jest.2026-12-05T03-52.md (686 passed, 0 failed). Rows AC-5 to AC-10, AC-24 to AC-26, and AC-35 to AC-37 are corrected against the code-review finding (each row now cites the tests of its own criterion).

## Spec acceptance criteria

| AC | Status | Evidence |
|---|---|---|
| AC-1 | PASS, checked | `test_shipped_default_loads`; final-qc-pytest |
| AC-2 | PASS, checked | `test_package_data_matches_epic_input`; final-qc-pytest |
| AC-3 | PASS, checked | `test_preparse_code_positive`, `test_preparse_code_negative`; final-qc-pytest |
| AC-4 | PASS, checked | `test_size_limit_boundary`; final-qc-pytest |
| AC-5 | PASS, checked | `test_bom_crlf_and_stylesheet_load_clean`, `test_entity_and_doctype_forbidden` (test_categories_parser.py); final-qc-pytest |
| AC-6 | PASS, checked | `test_structural_code_positive`, `test_structural_code_negative` (test_categories_validator.py); final-qc-pytest |
| AC-7 | PASS, checked | `test_unknown_attribute_ignored`, `test_unknown_element_rejected`, `test_attribute_values_stripped_into_model`; final-qc-pytest |
| AC-8 | PASS, checked | `test_group_prefix_normalized_match`, `test_group_prefix_mismatch`; final-qc-pytest |
| AC-9 | PASS, checked | `test_reference_resolution_matrix`, `test_unresolved_fragment_truncation` (test_categories_references.py), `test_unresolved_reference_issue`; final-qc-pytest |
| AC-10 | PASS, checked | `test_missing_date_rule_target`; final-qc-pytest |
| AC-11 | PASS, checked | `test_issues_collected_and_definition_none`; final-qc-pytest |
| AC-12 | PASS, checked | `test_serialize_round_trip_shipped_default`; final-qc-pytest |
| AC-13 | PASS, checked | `test_only_model_holds_category_names`; final-qc-pytest |
| AC-14 | PASS, checked | `test_hash_shape`, `test_hash_invariant_under_formatting`; final-qc-pytest |
| AC-15 | PASS, checked | `test_hash_changes_with_content`, `test_serialized_definition_hash_equal`; final-qc-pytest |
| AC-16 | PASS, checked | `test_upgrade_creates_table_idempotently`, `test_migration_registry_entry`; final-qc-pytest |
| AC-17 | PASS, checked | `test_record_is_idempotent_by_hash`, `test_list_versions_newest_first`; final-qc-pytest |
| AC-18 | PASS, checked | `test_round_trip_preserves_fields`; `test_postgres_round_trip_preserves_fields` (integration-marked, integration CI only); final-qc-pytest |
| AC-19 | PASS, checked | `test_w1_first_run_copies_shipped_default`; final-qc-pytest |
| AC-20 | PASS, checked | `test_w2_valid_reload_records_once`, `test_w2_reload_keeps_first_recorded_at`; final-qc-pytest |
| AC-21 | PASS, checked | `test_w3_invalid_reload_keeps_active`; final-qc-pytest |
| AC-22 | PASS, checked | `test_w4_history_fallback`; final-qc-pytest |
| AC-23 | PASS, checked | `test_w5_shipped_default_fallback`; final-qc-pytest |
| AC-24 | PASS, checked | `test_w6_io_failure_raises` (test_categories_working_copy.py); final-qc-pytest |
| AC-25 | PASS, checked | `test_profile_path`, `test_save_load_round_trip`, `test_save_writes_only_through_store` (test_categories_profile_store.py); final-qc-pytest |
| AC-26 | PASS, checked | `test_absent_file_loads_empty_valid`, `test_invalid_file_loads_empty_with_issues`; final-qc-pytest |
| AC-27 | PASS, checked | `test_profile_code_positive`, `test_profile_code_negative`, `test_child_limit_boundary`, `test_celebration_limit_boundary`; final-qc-pytest |
| AC-28 | PASS, checked | `test_label_pattern`, `test_month_day_validity`; final-qc-pytest |
| AC-29 | PASS, checked | `test_age_boundaries`; final-qc-pytest |
| AC-30 | PASS, checked | `test_projection_sorted_and_omits_unborn`, `test_projection_key_set`; final-qc-pytest |
| AC-31 | PASS, checked | `test_boundary_matrix`; final-qc-pytest |
| AC-32 | PASS, checked | `test_every_row_exercised`; final-qc-pytest |
| AC-33 | PASS, checked | `test_property_p1_determinism` to `test_property_p9_december_birthday_review`; final-qc-pytest |
| AC-34 | PASS, checked | `test_engine_is_pure`; final-qc-pytest |
| AC-35 | PASS, checked | `test_handshake_lists_sorted_d3_methods` (handshake list and `protocol_version` `1.0`), `test_every_example_validates` (existing methods unchanged); final-qc-pytest |
| AC-36 | PASS, checked | `test_every_example_validates`, `test_dispatcher_messages_validate` (test_sidecar_contract.py), `tests/desktop/contracts/protocol-v1.contract.test.ts`; final-qc-pytest, final-qc-jest |
| AC-37 | PASS, checked | `test_contract_completeness`, `test_handshake_lists_sorted_d3_methods`, "METHOD_NAMES lists the twenty-five v1 methods" (v1-methods.test.ts), "isAllowedMethod accepts every allowlisted method" (channels.test.ts); final-qc-pytest, final-qc-jest |
| AC-38 | PASS, checked | `test_reload_invalid_returns_not_accepted`, `test_profile_set_invalid_names_first_path`, `test_definition_io_error_maps_to_io_error`, `test_categories_methods_busy_while_task_runs`; final-qc-pytest |
| AC-39 | PASS, checked | `test_services_constructed_once`, `test_handshake_and_shutdown_construct_no_category_services`, `test_definition_recovers_after_storage_returns` (one services build; the failed configuration build is retried); final-qc-pytest |
| AC-40 | PASS, checked | `test_only_binding_imports_child1_packages`, `test_open_category_services_with_fake_providers`, `test_storage_unavailable_error_reexported`; final-qc-pytest |
| AC-41 | PASS, checked | `DefinitionStatusPanel.test.tsx`, `SettingsViewHost.test.tsx`, `SettingsView.test.tsx` ("calls status, versions, and profile once on mount and renders them"); final-qc-jest |
| AC-42 | PASS, checked | `SettingsView.test.tsx` ("shows the rejection, the issues, and the unchanged version, then refreshes versions", "shows the accepted message after an accepted reload"); final-qc-jest |
| AC-43 | PASS, checked | `FamilyProfileEditor.test.tsx`, `familyProfileForm.test.ts`, `SettingsView.test.tsx` (-32602 path, -32003 on save); final-qc-jest |
| AC-44 | PASS, checked | `SettingsView.test.tsx` ("shows the busy message on -32007 and does not retry"), `settingsState.test.ts`, `app.settings.test.tsx`, `app.test.tsx`, `app.status-banner.test.tsx`; final-qc-jest |
| AC-45 | PASS, checked | final-qc-typescript-static.2026-12-05T03-37.md (`npm run lint:arch` exit 0); `jest.config.cjs` unchanged in this cycle (scope-check.2026-12-05T03-53.md) |
| AC-46 | PASS, checked | "package:sidecar collects the categories package data" (package-desktop-entry.contract.test.ts); final-qc-jest |
| AC-47 | PASS, checked | scope-check.2026-12-05T03-53.md (0 matches for tmp_path, tmpdir, tempfile, time.sleep, setTimeout in the new and edited tests; in-memory SQLite with StaticPool; `child-N` labels and invented dates) |
| AC-48 | Local part PASS; unchecked (pending integration CI) | staged privacy scans before each commit of this cycle (all PRV counts 0); no host path in the new tests or evidence. Remaining: `Privacy scan` on the integration pull request into main. |
| AC-49 | PASS, checked | coverage-per-file.2026-12-05T03-53.md (four files PASS at 100% line and branch, no drop, no exclusion) |
| AC-50 | PASS, checked | scope-check.2026-12-05T03-53.md (every edited file below 500 lines; the new test file 166 lines; `sidecar_harness.py` unchanged at 502) |
| AC-51 | Local part PASS; unchecked (pending integration CI) | final-qc-python-static.2026-12-05T03-24.md, final-qc-pytest.2026-12-05T03-36.md, final-qc-typescript-static.2026-12-05T03-37.md, final-qc-jest.2026-12-05T03-52.md (all exit 0). Remaining: `CI Required Gate` on the integration pull request into main. |

## User-story items

| Item | Status | Evidence |
|---|---|---|
| US-1 item 1 (AC-1, AC-2) | PASS, checked | AC-1, AC-2 rows |
| US-1 item 2 (AC-19) | PASS, checked | AC-19 row |
| US-1 item 3 (AC-46) | PASS, checked | AC-46 row |
| US-2 item 1 (AC-3 to AC-11) | PASS, checked | AC-3 to AC-11 rows |
| US-2 item 2 (AC-21 to AC-23) | PASS, checked | AC-21 to AC-23 rows |
| US-2 item 3 (AC-14 to AC-17, AC-20) | PASS, checked | AC-14 to AC-17, AC-20 rows |
| US-3 item 1 (AC-25 to AC-28) | PASS, checked | AC-25 to AC-28 rows |
| US-3 item 2 (AC-47, AC-48) | Unchecked (pending integration CI) | AC-47 PASS; AC-48 local part PASS, CI part pending |
| US-4 item 1 (AC-31, AC-32) | PASS, checked | AC-31, AC-32 rows |
| US-4 item 2 (AC-33) | PASS, checked | AC-33 row |
| US-4 item 3 (AC-13, AC-34) | PASS, checked | AC-13, AC-34 rows |
| US-5 item 1 (AC-29, AC-30) | PASS, checked | AC-29, AC-30 rows |
| US-5 item 2 (AC-39, AC-40) | PASS, checked | AC-39, AC-40 rows |
| US-6 item 1 (AC-35 to AC-38) | PASS, checked | AC-35 to AC-38 rows |
| US-6 item 2 (AC-41 to AC-45) | PASS, checked | AC-41 to AC-45 rows |
| US-6 item 3 (AC-49 to AC-51) | Unchecked (pending integration CI) | AC-49, AC-50 PASS; AC-51 local part PASS, CI part pending |

## Remediation inventory items

| Item | Status | Tests | Evidence |
|---|---|---|---|
| F1-MAP | PASS | `test_definition_methods_answer_invalid_state_while_storage_unavailable`, `test_version_store_failure_after_build_answers_invalid_state`, `test_dispatcher_answers_invalid_state_without_error_log` | task-check.R1-P1-T2.2026-12-05T03-11.md, phase-gate.R1-P1.2026-12-05T03-15.md |
| F1-PROFILE | PASS | `test_profile_store_available_while_storage_unavailable`, `test_profile_get_succeeds_while_storage_unavailable`, `test_profile_set_succeeds_while_storage_unavailable` | task-check.R1-P1-T1.2026-12-05T03-09.md, task-check.R1-P1-T2.2026-12-05T03-11.md |
| F1-RENDERER | PASS | `describeSettingsError` -32002 rows, `isStorageUnavailable` cases, "loads the profile without the definition on definitionUnavailable", the `SettingsView` -32002 cases | task-check.R1-P2-T1.2026-12-05T03-17.md, task-check.R1-P2-T2.2026-12-05T03-20.md, phase-gate.R1-P2.2026-12-05T03-22.md |
| F1-SPEC | PASS | spec search (5 lines match `-32002`) and the unchanged AC checkbox lines | task-check.R1-P2-T3.2026-12-05T03-21.md |
| M1-ENGINE | PASS | `test_version_store_resolves_engine_per_operation`, `test_version_store_upgrades_once_per_engine` | task-check.R1-P1-T1.2026-12-05T03-09.md |

### Acceptance Criteria Status
- Source: .dev/active/0067-category-configuration/spec.md, .dev/active/0067-category-configuration/user-story.md
- Total AC items: 66 (spec 51, user story 15)
- Checked off (delivered): 62 (spec 49, user story 13)
- Remaining (unchecked): 4
- Items remaining: spec AC-48 (pending integration CI), spec AC-51 (pending integration CI), user story US-3 item 2 (pending integration CI), user story US-6 item 3 (pending integration CI)
