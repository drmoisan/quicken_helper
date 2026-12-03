# Acceptance Criteria Verification ([P4-T6])

Timestamp: 2026-12-03T02-36
Command: mapping of spec AC-1 to AC-26 to the evidence artifacts of this run
EXIT_CODE: 0
Output Summary: AC-1 to AC-25 PASS and checked in `spec.md`. AC-26 PASS for its branch-diff half; its pull-request-body half is pending for the orchestrator (statements in `evidence/other/follow-ups.2026-12-03T02-34.md`), so the box stays unchecked. AC-27 is CI-dependent and pending (not listed below; orchestrator-verified at S9).

| AC | Status | Evidence artifact |
|---|---|---|
| AC-1 | PASS | `evidence/other/task-check.P1-T1.2026-12-03T02-23.md`; module `quicken_helper/controllers/cross_reference_registry.py` |
| AC-2 | PASS | `evidence/other/task-check.P1-T1.2026-12-03T02-23.md` (`test_link_sets_both_directions`, `test_absent_values_return_none_and_false`) |
| AC-3 | PASS | same (`test_link_evicts_prior_partner[left-only|right-only|both]`, `test_relink_existing_pair_is_noop`) |
| AC-4 | PASS | same (`test_link_rejects_none[left|right]`) |
| AC-5 | PASS | same (`test_unlink_left_present_and_absent`, `test_unlink_right_present_and_absent`) |
| AC-6 | PASS | same (`test_clear_empties_registry`) |
| AC-7 | PASS | same (`test_replace_all_sets_pairs_in_input_order`, `test_replace_all_accepts_generator`) |
| AC-8 | PASS | same (`test_replace_all_rejects_invalid_input`, 5 cases) |
| AC-9 | PASS | same (`test_snapshot_order_rules`, `test_snapshot_is_isolated`, `test_snapshot_json_round_trip[int|str]`) |
| AC-10 | PASS | `evidence/other/task-check.P1-T1.2026-12-03T02-23.md` and `evidence/qa-gates/final-qc-pytest.2026-12-03T02-36.md` (`test_operation_sequences_preserve_invariant`) |
| AC-11 | PASS | `evidence/qa-gates/scope-check.2026-12-03T02-36.md` (purity Greps, imports) |
| AC-12 | PASS | `evidence/qa-gates/scope-check.2026-12-03T02-36.md` (`_pairs_ix` Grep, no match); `MatchSession.__init__` creates `self._links` |
| AC-13 | PASS | `evidence/qa-gates/final-qc-pytest.2026-12-03T02-36.md` (941 passed); `evidence/qa-gates/scope-check.2026-12-03T02-36.md` (tests diff) |
| AC-14 | PASS | `evidence/regression-testing/fail-before.match-session.2026-12-03T02-26.md`; `evidence/other/task-check.P2-T2.2026-12-03T02-27.md` |
| AC-15 | PASS | same pair (`test_index_lookups_return_partner_or_none`, `test_index_lookups_reject_out_of_range`) |
| AC-16 | PASS | same pair (`test_pair_indices_sorted_copy`, `test_pairing_snapshot_json_round_trip`) |
| AC-17 | PASS | `evidence/regression-testing/fail-before.category.2026-12-03T02-29.md`; `evidence/regression-testing/pass-after.category.2026-12-03T02-30.md` |
| AC-18 | PASS | same pair (`test_mapping_setter_rejects_many_to_one`, `test_mapping_setter_replaces_whole_mapping`) |
| AC-19 | PASS | same pair (`test_auto_match_evicts_entry_with_same_qif_name` failing before, passing after) |
| AC-20 | PASS | `evidence/other/intentional-test-updates.2026-12-03T02-29.md`; final pytest run |
| AC-21 | PASS | `evidence/regression-testing/pass-after.category.2026-12-03T02-30.md`; `test_apply_to_excel_leaves_unmapped_empty_key` added because the existing test asserts only a mapped `""` key |
| AC-22 | PASS | `evidence/qa-gates/coverage-per-file.2026-12-03T02-36.md` |
| AC-23 | PASS | `evidence/qa-gates/final-qc-pytest.2026-12-03T02-36.md` (`--totals`); `evidence/qa-gates/coverage-per-file.2026-12-03T02-36.md` (`--changed-lines`) |
| AC-24 | PASS | `evidence/qa-gates/final-qc-python-static.2026-12-03T02-36.md` |
| AC-25 | PASS | `evidence/qa-gates/scope-check.2026-12-03T02-36.md` (line counts, token counts) |
| AC-26 | PARTIAL (pending orchestrator) | Branch-diff half: `evidence/qa-gates/scope-check.2026-12-03T02-36.md` (never-edited paths empty). Pull-request-body half: statements in `evidence/other/follow-ups.2026-12-03T02-34.md`; not verifiable until the pull request exists. |
