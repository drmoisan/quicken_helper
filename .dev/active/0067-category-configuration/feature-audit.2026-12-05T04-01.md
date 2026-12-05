# Feature Audit: Category Configuration (#67)

---

**Audit Date:** 2026-12-05
**Feature Folder:** `.dev/active/0067-category-configuration`
**Base Branch:** `origin/epic/all-in-one-helper-integration`
**Head Branch:** `feature/category-configuration-67-r1`
**Work Mode:** `full-feature`
**Audit Type:** Re-audit (R4) after remediation cycle 1 (epic #62 child 2, fast mode, `child_ci: integration_only`)

---

## Scope and Baseline

- **Base branch:** `origin/epic/all-in-one-helper-integration` (resolved `e2066673b79942f9dc1fb5b0d5baf8a7da14205e`)
- **Head branch/commit:** `feature/category-configuration-67-r1` (commit `75c25e36e14123a6d06e4d833539e8becd40153f`; no pull request and no workflow run at review time)
- **Merge base:** `e2066673b79942f9dc1fb5b0d5baf8a7da14205e`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-05 03:59:00 UTC, head `75c25e3`, current) and `git diff origin/epic/all-in-one-helper-integration...HEAD` (163 paths)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `evidence/baseline/*` (Phase 0), `evidence/remediation-baseline/*` (cycle 1), task checks `R1-P1-T1` to `R1-P2-T3`, phase gates `R1-P1` and `R1-P2`, `evidence/qa-gates/final-qc-python-static.2026-12-05T03-24.md`, `final-qc-pytest.2026-12-05T03-36.md`, `final-qc-typescript-static.2026-12-05T03-37.md`, `final-qc-jest.2026-12-05T03-52.md`, `coverage-per-file.2026-12-05T03-53.md`, `scope-check.2026-12-05T03-53.md`, `self-review.2026-12-05T03-56.md`, `evidence/other/ac-verification.2026-12-05T03-55.md`; initial-review evidence `privacy-tree-scan.2026-12-05T00-38.md`, `child1-binding.2026-12-04T23-32.md`
  - Additional evidence: reviewer read of `artifacts/python/coverage.json` and `artifacts/typescript/coverage/coverage-summary.json`; reviewer storage-outage probe through the real binding and the dispatcher harness (see the policy audit, section 7)
- **Feature folder used:** `.dev/active/0067-category-configuration`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (AC-1 to AC-51) and `user-story.md` `## Acceptance Criteria` (15 items under US-1 to US-6)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The `issue.md` early-draft checklist is not an AC source.
- **Scope note:** AC-48 and AC-51 and the user-story items citing them depend on the CI run of the integration pull request. Per `### CI-Dependent Criteria` of the `acceptance-criteria-tracking` skill they stay unchecked and are recorded as UNVERIFIED (pending integration CI); under the child CI opt-out they do not block the child.
- **Cycle note:** final QC was measured at `f7fee40`; the later commit `75c25e3` changes only feature-folder files, so every test citation below refers to the reviewed tree.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0067-category-configuration/spec.md` — AC-1 to AC-51
- `.dev/active/0067-category-configuration/user-story.md` — 15 items

### From spec.md

1. AC-1 to AC-13: definition loading and validation.
2. AC-14 to AC-18: content hash and version history.
3. AC-19 to AC-24: working copy state machine W1 to W6.
4. AC-25 to AC-30: family profile.
5. AC-31 to AC-34: date-rule engine.
6. AC-35 to AC-40: sidecar methods.
7. AC-41 to AC-45: renderer settings panel.
8. AC-46 to AC-51: packaging, privacy, coverage, file size, toolchains and CI.

### From user-story.md

1. US-1 (3 items), US-2 (3 items), US-3 (2 items), US-4 (3 items), US-5 (2 items), US-6 (3 items).

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC-1 shipped default 82 / 18 / 0 issues, both targets | PASS | `test_shipped_default_loads` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 2 | AC-2 package data hash equals epic input | PASS | `test_package_data_matches_epic_input` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 3 | AC-3 pre-parse codes positive and negative | PASS | `test_preparse_code_positive`, `test_preparse_code_negative` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 4 | AC-4 size boundary | PASS | `test_size_limit_boundary` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 5 | AC-5 BOM, CRLF, stylesheet; ENTITY and DOCTYPE | PASS | `test_bom_crlf_and_stylesheet_load_clean`, `test_entity_and_doctype_forbidden` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 6 | AC-6 structural codes with full element path and reason | PASS | `test_structural_code_positive`, `test_structural_code_negative`, `test_text_inside_group_and_category_and_tail_reported`, `test_unexpected_text_reason_truncated_to_40_characters` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 7 | AC-7 unknown attribute ignored, unknown element rejected | PASS | `test_unknown_attribute_ignored`, `test_unknown_element_rejected` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 8 | AC-8 group prefix (D-V2) | PASS | `test_group_prefix_normalized_match`, `test_group_prefix_mismatch` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 9 | AC-9 reference resolution (D-V3) | PASS | `test_reference_resolution_matrix`, `test_unresolved_fragment_truncation`, `test_unresolved_reference_issue` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 10 | AC-10 missing date-rule targets | PASS | `test_missing_date_rule_target` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 11 | AC-11 all issues collected, definition `None`, no raise | PASS | `test_issues_collected_and_definition_none`, `test_semantic_issues_without_structural_issues`, `test_load_result_invariant_enforced` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 12 | AC-12 serializer round trip | PASS | `test_serialize_round_trip_shipped_default`, `test_serialized_definition_hash_equal` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 13 | AC-13 category-name literal scan | PASS | `test_only_model_holds_category_names` over the four roots | final-QC pytest (2026-12-05T03-36) | Already checked |
| 14 | AC-14 hash shape and invariance | PASS | `test_hash_shape`, `test_hash_invariant_under_formatting` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 15 | AC-15 hash changes with content and order | PASS | `test_hash_changes_with_content` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 16 | AC-16 `upgrade` idempotent; single migration id | PASS | `test_upgrade_creates_table_idempotently`, `test_migration_registry_entry` | final-QC pytest (2026-12-05T03-36) | Already checked. Catalog registration is a separate Medium note (code review). |
| 17 | AC-17 `record` idempotent; ordering; `latest` | PASS | `test_record_is_idempotent_by_hash`, `test_list_versions_newest_first`, `test_latest_none_when_empty` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 18 | AC-18 round trip; Postgres test integration-marked | PASS | `test_round_trip_preserves_fields`; `test_postgres_round_trip_preserves_fields` exists with `@pytest.mark.integration` (line 141) | final-QC pytest (2026-12-05T03-36); reviewer Grep | Already checked. The criterion requires existence and marking only; the run occurs in CI. |
| 19 | AC-19 W1 first run | PASS | `test_w1_first_run_copies_shipped_default` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 20 | AC-20 W2 valid reload recorded once | PASS | `test_w2_valid_reload_records_once`, `test_w2_reload_keeps_first_recorded_at` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 21 | AC-21 W3 invalid reload keeps active, no rewrite | PASS | `test_w3_invalid_reload_keeps_active`, `test_w3_deleted_working_copy_reload_keeps_active` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 22 | AC-22 W4 history fallback | PASS | `test_w4_history_fallback` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 23 | AC-23 W5 shipped-default fallback | PASS | `test_w5_shipped_default_fallback`, `test_w5_unloadable_history_falls_back_to_shipped_default` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 24 | AC-24 W6 I/O failure | PASS | `test_w6_io_failure_raises`, `test_w6_reload_read_failure_keeps_active` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 25 | AC-25 profile path, store-only I/O, round trip | PASS | `test_profile_path`, `test_save_writes_only_through_store`, `test_save_load_round_trip` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 26 | AC-26 absent and invalid profile files | PASS | `test_absent_file_loads_empty_valid`, `test_invalid_file_loads_empty_with_issues` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 27 | AC-27 each profile code positive and negative; limits | PASS | `test_profile_code_positive`, `test_profile_code_negative`, `test_child_limit_boundary`, `test_celebration_limit_boundary` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 28 | AC-28 label and month-day boundaries | PASS | `test_label_pattern`, `test_month_day_validity` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 29 | AC-29 age boundaries | PASS | `test_age_boundaries`, `test_observed_feb_29` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 30 | AC-30 LLM projection | PASS | `test_projection_sorted_and_omits_unborn`, `test_projection_key_set` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 31 | AC-31 BM-1 to BM-50 | PASS | `test_boundary_matrix` (ids `BM-1` to `BM-50`) | final-QC pytest (2026-12-05T03-36) | Already checked |
| 32 | AC-32 every decision row exercised | PASS | `test_every_row_exercised` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 33 | AC-33 properties P1 to P9 with derandomized settings | PASS | `test_property_p1_determinism` to `test_property_p9_december_birthday_review`; `database=None` count 9 equals `@settings` count 9 | final-QC pytest (2026-12-05T03-36); scope check | Already checked |
| 34 | AC-34 engine purity | PASS | `test_engine_is_pure` | final-QC pytest (2026-12-05T03-36) | Already checked |
| 35 | AC-35 handshake lists six methods, version 1.0, no existing change | PASS | `test_handshake_lists_sorted_d3_methods`; only `common.schema.json` gains definitions among existing contract files | final-QC pytest (2026-12-05T03-36); diff | Already checked |
| 36 | AC-36 schemas, examples, shared definitions validate | PASS | `test_every_example_validates`, `test_dispatcher_messages_validate`, `protocol-v1.contract.test.ts` | final-QC pytest (2026-12-05T03-36) and Jest | Already checked |
| 37 | AC-37 count-bearing tests updated; name sets equal | PASS | `test_contract_completeness` (30 schema files), `v1-methods.test.ts` (25), `channels.test.ts` (22), re-derived for the integration base, which already carried three child-1 methods | final-QC pytest (2026-12-05T03-36) and Jest | Already checked. Counts differ from the spec table because the spec assumed no other child merged first, as the spec states. |
| 38 | AC-38 reload not accepted, -32602 path, -32003, -32007 | PASS | `test_reload_invalid_returns_not_accepted`, `test_profile_set_invalid_names_first_path`, `test_definition_io_error_maps_to_io_error`, `test_categories_methods_busy_while_task_runs` | final-QC pytest (2026-12-05T03-36) | Already checked. The cycle adds the -32002 storage mapping (outside this criterion; prior Blocker 1 resolved); `test_sidecar_handlers_categories.py` adapted to the keyword-only `CategoryServices` constructor and passes. |
| 39 | AC-39 lazy construction, cached | PASS | `test_handshake_and_shutdown_construct_no_category_services`, `test_services_constructed_once`, `test_definition_recovers_after_storage_returns` (`calls == 1`) | final-QC pytest (2026-12-05T03-36) | Already checked. Services are built once; only the configuration build is retried after an outage. |
| 40 | AC-40 binding is the only child-1 importer; fake-provider test | PASS | `test_only_binding_imports_child1_packages`, `test_open_category_services_with_fake_providers` | final-QC pytest (2026-12-05T03-36) | Already checked. The scan covers this child's modules; child 1's own sidecar modules import its packages on the integration base (initial code review Info). The cycle imports `StorageUnavailableError` through `binding` and `storage_error_to_rpc` from `foundation_services` (neither is a `settings` or `storage` import); the scan passes. |
| 41 | AC-41 host outside shell; mount calls and display | PASS | `SettingsViewHost.test.tsx`, `SettingsView.test.tsx`, `DefinitionStatusPanel.test.tsx` | final-QC Jest (2026-12-05T03-52) | Already checked. The cycle adds the storage-only outage display (spec renderer behavior bullet), tested in `SettingsView.test.tsx`. |
| 42 | AC-42 reload rejection display and version refresh | PASS | `SettingsView.test.tsx` | final-QC Jest (2026-12-05T03-52) | Already checked |
| 43 | AC-43 profile editor rows, Save gating, errors | PASS | `FamilyProfileEditor.test.tsx`, `familyProfileForm.test.ts`, `SettingsView.test.tsx` | final-QC Jest (2026-12-05T03-52) | Already checked |
| 44 | AC-44 busy message, no retry, no status listener, existing app tests unchanged | PASS | `SettingsView.test.tsx`, `settingsState.test.ts`, `app.settings.test.tsx`; `app.test.tsx` and `app.status-banner.test.tsx` not in the diff and passing | final-QC Jest (2026-12-05T03-52); diff | Already checked |
| 45 | AC-45 `lint:arch` and `settingsProductionFiles` | PASS | `npm run lint:arch` exit 0; `jest.config.cjs` lists the seven executable files | final-QC static; diff | Already checked |
| 46 | AC-46 `--collect-data` contract test; `ci.yml` and `CLAUDE.md` unchanged | PASS | `package-desktop-entry.contract.test.ts`; diff stat of both files empty | final-QC Jest (2026-12-05T03-52); diff | Already checked |
| 47 | AC-47 test isolation and synthetic profiles | PASS | scope-check Greps; reviewer read of the file-store test | scope check | Already checked |
| 48 | AC-48 `Privacy scan` passes; no absolute host path | UNVERIFIED | Local tree scan PRV001-PRV012 all 0; reviewer scan of added lines finds only the `C:/Users/user` placeholder | `privacy-tree-scan.2026-12-05T00-38.md`; staged scans before each cycle commit (`self-review.2026-12-05T03-56.md` row 41); diff scan | Pending integration CI; left unchecked |
| 49 | AC-49 coverage of every new or modified production file | PASS | 27 of 27 files at 100% / 100%, including the four cycle files; no exclusion | `coverage-per-file.2026-12-05T03-53.md`; reviewer coverage read | Already checked |
| 50 | AC-50 new files under 500 lines; `payloads.py`; baseline | PASS | largest new file 452 (`profile.py`); `payloads.py` and `config/file-size-baseline.json` unchanged | reviewer line count; diff | Already checked |
| 51 | AC-51 toolchains pass and `CI Required Gate` succeeds | UNVERIFIED | Local toolchains all exit 0 | final-QC artifacts | Pending integration CI; left unchecked |
| 52 | US-1 shipped default and hash match | PASS | AC-1, AC-2 | as above | Already checked |
| 53 | US-1 first run copies to working copy | PASS | AC-19 | as above | Already checked |
| 54 | US-1 frozen sidecar `--collect-data` | PASS | AC-46 | as above | Already checked |
| 55 | US-2 every validation code tested | PASS | AC-3 to AC-11 | as above | Already checked |
| 56 | US-2 keep-last-valid and fallbacks | PASS | AC-21 to AC-23 | as above | Already checked |
| 57 | US-2 history by content hash | PASS | AC-14 to AC-17, AC-20 | as above | Already checked |
| 58 | US-3 profile stored only at data dir, validated | PASS | AC-25 to AC-28 | as above | Already checked |
| 59 | US-3 synthetic test data and privacy scanner green | UNVERIFIED | AC-47 PASS; AC-48 pending | as above | Pending integration CI; left unchecked |
| 60 | US-4 boundary matrix and rows | PASS | AC-31, AC-32 | as above | Already checked |
| 61 | US-4 properties P1 to P9 | PASS | AC-33 | as above | Already checked |
| 62 | US-4 engine purity and name literals | PASS | AC-13, AC-34 | as above | Already checked |
| 63 | US-5 content hash and projection | PASS | AC-29, AC-30; `ActiveDefinition.content_hash` | as above | Already checked |
| 64 | US-5 binding and lazy services | PASS | AC-39, AC-40 | as above | Already checked |
| 65 | US-6 additive sidecar methods | PASS | AC-35 to AC-38 | as above | Already checked |
| 66 | US-6 settings panel behavior | PASS | AC-41 to AC-45 | as above | Already checked |
| 67 | US-6 coverage, toolchains, CI | UNVERIFIED | AC-49, AC-50 PASS; AC-51 pending | as above | Pending integration CI; left unchecked |

---

## Summary

**Overall Feature Readiness:** Every acceptance criterion that can be verified locally passes, and the prior blocking code-review finding (`categories-storage-unavailable-internal-error`) is resolved. The child is ready for its local-QC gate; four CI-dependent items wait for the integration pull request.

**Criteria summary:**
- **PASS:** 62 criteria (49 spec, 13 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 4 criteria (AC-48, AC-51, US-3 item 2, US-6 item 3; pending integration CI, non-blocking under `child_ci: integration_only`)
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. AC-48 and AC-51 wait for `Privacy scan` and `CI Required Gate` on the integration pull request.

**Resolved since the initial audit:** with storage not ready, the definition and version methods answer -32002 with `data.required` `storage`, the profile methods work, and the renderer shows the storage message with the profile editor. This supports the US-2 intent ("a typing error never stops the application") and the US-6 profile editor in that state.

**Recommended follow-up verification steps:**

1. On the integration pull request, confirm `Privacy scan` and `CI Required Gate`, then check off AC-48, AC-51, and the two user-story items.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files. All 62 were already checked at the reviewed head, so this review checked off no new item and made no edit to `spec.md` or `user-story.md`.
- AC-48, AC-51, US-3 item 2, and US-6 item 3 stay unchecked (pending integration CI).

### AC Status Summary

- Source: `.dev/active/0067-category-configuration/spec.md`, `.dev/active/0067-category-configuration/user-story.md`
- Total AC items: 66 (51 spec, 15 user story)
- Checked off (delivered): 62 (49 spec, 13 user story)
- Remaining (unchecked): 4 (2 spec, 2 user story)
- Items remaining: AC-48 (privacy scanner passes in CI; no absolute host path); AC-51 (toolchains pass and `CI Required Gate` succeeds); US-3 item "Tests use only `child-N` labels and invented dates, create no temporary files, and the privacy scanner stays green"; US-6 item "Every new or modified production file meets 85% line and 75% branch coverage, and the toolchains and CI pass"

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0067-category-configuration/spec.md` | 51 | 49 | 2 | AC-48, AC-51 pending integration CI. |
| `.dev/active/0067-category-configuration/user-story.md` | 15 | 13 | 2 | US-3 item 2, US-6 item 3 pending integration CI. |
