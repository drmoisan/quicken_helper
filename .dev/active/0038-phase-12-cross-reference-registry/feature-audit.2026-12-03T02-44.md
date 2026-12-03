# Feature Audit: Phase 12 Cross-Reference Registry (#38)

---

**Audit Date:** 2026-12-03
**Feature Folder:** `.dev/active/0038-phase-12-cross-reference-registry`
**Base Branch:** `origin/main`
**Head Branch:** `feature/phase-12-cross-reference-registry-38`
**Work Mode:** `full-feature`
**Audit Type:** First review

---

## Scope and Baseline

- **Base branch:** `origin/main` (commit `16dd9810c0768d9f4d04a3a058e3e9c8af28fc7c`)
- **Head branch/commit:** `feature/phase-12-cross-reference-registry-38` (commit `7525ac394ceb2a26731509282275df4c86916490`, pull request #39)
- **Merge base:** `16dd9810c0768d9f4d04a3a058e3e9c8af28fc7c`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-03 02:39:55 UTC at head `7525ac394ceb2a26731509282275df4c86916490`) and `git diff 16dd981..7525ac3`
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0038-phase-12-cross-reference-registry/evidence/**`
  - Additional evidence: `gh pr view 39 --json headRefOid,statusCheckRollup,body`, `gh api .../actions/runs/47021712811`, and the run log (reviewer run; all five checks pass at the reviewed head); reviewer read of `artifacts/python/coverage.json` of the final run; `artifacts/pr_body_38.md`
- **Feature folder used:** `.dev/active/0038-phase-12-cross-reference-registry`
- **Requirements source:** `spec.md` (AC-1 to AC-27) and `user-story.md` (13 criteria)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The checkboxes under `## Acceptance Criteria (early draft)` in `issue.md` are not acceptance criteria for this mode; spec `## Scope Revisions` governs where it differs from the draft.
- **Scope note:** At the committed head, AC-1 to AC-25 are checked in `spec.md`; AC-26, AC-27, and the Definition of Done are checked only in the working tree, as are the last user-story items. Policy conditions are recorded in `policy-audit.2026-12-03T02-44.md`.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0038-phase-12-cross-reference-registry/spec.md` — AC-1 to AC-27
- `.dev/active/0038-phase-12-cross-reference-registry/user-story.md` — Story 1 (5 criteria) and Story 2 (8 criteria)

### From spec.md

1. AC-1: `CrossReferenceRegistry` generic over `L` and `R` with the eleven public operations and signatures.
2. AC-2: `link` and both-direction lookup; absent values return `None` and `False`.
3. AC-3: `link` eviction on the left, the right, and both sides; relink no-op.
4. AC-4: `link` with `None` raises `ValueError`, registry unchanged.
5. AC-5: `unlink_left` and `unlink_right` present and absent.
6. AC-6: `clear` empties the registry.
7. AC-7: `replace_all` valid input in input order; accepts a generator.
8. AC-8: `replace_all` rejection cases with the `repr` of the first offending value, registry unchanged.
9. AC-9: `snapshot` order, isolation, and JSON round trip.
10. AC-10: parametrized operation-sequence tests with the invariant after every step.
11. AC-11: registry module imports only the standard library and performs no I/O.
12. AC-12: `MatchSession` stores pairings only in a `CrossReferenceRegistry[int, int]`; Grep for removed names empty.
13. AC-13: no existing test file other than `test_category_match_session.py` modified; every existing test passes.
14. AC-14: session scenario tests (consistency, `auto_match` discards manual pairs, return equals `pairs`, value-equal transactions).
15. AC-15: `excel_index_for` and `bank_index_for` partner, `None`, and `IndexError` messages.
16. AC-16: `pair_indices` and `pairing_snapshot` form, order, JSON round trip, isolation.
17. AC-17: `CategoryMatchSession` mapping only in a `CrossReferenceRegistry[str, str]`; getter isolation.
18. AC-18: `mapping` setter replaces and rejects many-to-one with the session unchanged.
19. AC-19: `auto_match` eviction rule, with fail-before record.
20. AC-20: item-assignment rewrites are the only changes to existing tests in that file.
21. AC-21: `manual_match`, `manual_unmatch`, `unmatched`, `apply_to_excel` results unchanged, including the `""` key.
22. AC-22: per-file coverage at or above 85% / 75% and not below Phase 0.
23. AC-23: repository totals at or above 85% / 75%; no added executable line in `missing_lines`.
24. AC-24: Black, Ruff, Pyright clean in one pass.
25. AC-25: file sizes at most 800 lines; baseline unchanged; no suppression, exclusion, dependency, or temporary-file use added.
26. AC-26: no never-edited file changed; PR body states the `mapping` and `auto_match` changes.
27. AC-27: workflow `CI` green on the PR head for all five checks.

### From user-story.md

28. US1-1: registry operations and JSON-serializable snapshot (AC-1, 2, 5, 6, 7, 9).
29. US1-2: index lookups with `None` and `IndexError` (AC-15).
30. US1-3: `pair_indices` and `pairing_snapshot` (AC-16).
31. US1-4: isolated `mapping` copy (AC-17).
32. US1-5: pure registry module (AC-11).
33. US2-1: eviction, `None` rejection, `replace_all` rejection (AC-3, 4, 8).
34. US2-2: operation-sequence tests (AC-10).
35. US2-3: `MatchSession` pairings only in the registry (AC-12).
36. US2-4: existing behavior and tests unchanged; session views consistent (AC-13, 14, 21).
37. US2-5: `CategoryMatchSession` mapping only in the registry; setter rejects many-to-one (AC-17, 18).
38. US2-6: `auto_match` eviction with fail-before; rewrites are the only edits (AC-19, 20).
39. US2-7: coverage, toolchain, size, prohibited-edit, and suppression checks (AC-22 to AC-26).
40. US2-8: CI green on the PR head (AC-27).

(Criterion text above omits each item's `Verification:` clause for brevity; the evaluation below applies the full verification clause from the source file.)

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC-1 registry API | PASS | `cross_reference_registry.py` defines `CrossReferenceRegistry[L: Hashable, R: Hashable]` with `link`, `unlink_left`, `unlink_right`, `right_of`, `left_of`, `has_left`, `has_right`, `clear`, `replace_all`, `snapshot`, `__len__` and the specified signatures; each is called in `test_cross_reference_registry.py`. | reviewer file read | Already checked |
| 2 | AC-2 link and lookup | PASS | `test_link_sets_both_directions`, `test_absent_values_return_none_and_false`. | reviewer file read; CI 941 passed | Already checked |
| 3 | AC-3 eviction | PASS | `test_link_evicts_prior_partner` (left, right, both) and `test_relink_existing_pair_is_noop`; sequence rows `link-evict-*`, `relink-noop`. Reviewer trace of every `link` case. | reviewer trace | Already checked |
| 4 | AC-4 `None` rejection | PASS | `test_link_rejects_none` (two rows) with `pytest.raises(ValueError)` and snapshot comparison. | reviewer file read | Already checked |
| 5 | AC-5 unlink | PASS | `test_unlink_left_present_and_absent`, `test_unlink_right_present_and_absent`. | reviewer file read | Already checked |
| 6 | AC-6 clear | PASS | `test_clear_empties_registry` (`len 0`, empty snapshot, all four values absent). | reviewer file read | Already checked |
| 7 | AC-7 `replace_all` valid | PASS | `test_replace_all_sets_pairs_in_input_order`, `test_replace_all_accepts_generator`. | reviewer file read | Already checked |
| 8 | AC-8 `replace_all` rejection | PASS | `test_replace_all_rejects_invalid_input` five rows (duplicate left, duplicate right, repeated pair, `None` left, `None` right) with `match=re.escape(repr(offending))` and pre/post snapshot equality. Implementation validates fully before `clear()`. | reviewer file read | Already checked |
| 9 | AC-9 snapshot | PASS | `test_snapshot_order_rules`, `test_snapshot_is_isolated`, `test_snapshot_json_round_trip` (int and str). | reviewer file read | Already checked |
| 10 | AC-10 sequences | PASS | `test_operation_sequences_preserve_invariant` (eight sequences; `assert_invariant` after every step); passes in `final-qc-pytest.2026-12-03T02-36.md` and CI. | reviewer file read | Already checked. Optional strengthening noted in code review (Info). |
| 11 | AC-11 purity | PASS | Only import: `from collections.abc import Hashable, Iterable`; Grep for `open(`, `logging`, `tkinter`, `pandas` in the module returns no match (`scope-check.2026-12-03T02-36.md`; reviewer file read). | Grep | Already checked |
| 12 | AC-12 single store | PASS | `__init__` sets `self._links: CrossReferenceRegistry[int, int]`; reviewer Grep of `quicken_helper/` for `_pairs_ix|_auto_pairs_cache|used_excel` returns no match. | Grep | Already checked |
| 13 | AC-13 behavior unchanged | PASS | `git diff --name-status 16dd981..7525ac3 -- tests/` lists two added files and `M tests/controllers/test_category_match_session.py` only; 941 passed locally and in CI. Reviewer equivalence trace of `auto_match`, `manual_match`, `manual_unmatch`, `pairs`, `unmatched_*`, `nonmatch_reason` against the base (code review). | `git diff --name-status` (reviewer) | Already checked |
| 14 | AC-14 session scenarios | PASS | `test_match_unmatch_rematch_keeps_views_consistent`, `test_auto_match_discards_manual_matches`, `test_auto_match_return_equals_pairs`, `test_value_equal_bank_transactions_stay_distinct_by_index`. | reviewer file read | Already checked |
| 15 | AC-15 index lookups | PASS | `test_index_lookups_return_partner_or_none`; `test_index_lookups_reject_out_of_range` rows at `-1` and at the list length for both sides with exact messages. | reviewer file read | Already checked |
| 16 | AC-16 plain-data accessors | PASS | `test_pair_indices_sorted_copy`, `test_pairing_snapshot_json_round_trip` (exact keys, order, JSON, isolation). | reviewer file read | Already checked |
| 17 | AC-17 category store and getter | PASS | `self._links: CrossReferenceRegistry[str, str]` is the only mapping state; getter `dict(self._links.snapshot())`; `test_mapping_getter_returns_isolated_copy`. | reviewer file read | Already checked |
| 18 | AC-18 setter | PASS | `test_mapping_setter_replaces_whole_mapping`, `test_mapping_setter_rejects_many_to_one` (session unchanged). | reviewer file read | Already checked |
| 19 | AC-19 `auto_match` eviction | PASS | `test_auto_match_evicts_entry_with_same_qif_name` asserts `{"E2": "Q"}`; failing run in `evidence/regression-testing/fail-before.category.2026-12-03T02-29.md` (4 failed against the unmodified module); passing in `pass-after.category.2026-12-03T02-30.md` and final QA. | reviewer file read | Already checked |
| 20 | AC-20 rewrites only | PASS | Reviewer diff: two existing lines changed (item assignment to whole-dictionary assignment, same content); all other changes are added tests; recorded in `intentional-test-updates.2026-12-03T02-29.md`. | `git diff 16dd981..7525ac3 -- tests/controllers/test_category_match_session.py` | Already checked |
| 21 | AC-21 other methods unchanged | PASS | Return values and messages unchanged (reviewer diff); existing tests pass, including `test_apply_to_excel_maps_missing_and_numeric_cells`, which maps the `""` key (`s.mapping = {"Food": "Groceries", "": "Uncategorized"}`, pre-existing). | reviewer diff read | Already checked |
| 22 | AC-22 per-file coverage | PASS | `cross_reference_registry.py` 100.00% / 100.00%; `match_session.py` 100.00% / 97.73% (Phase 0 99.38% / 95.16%); `category_match_session.py` 100.00% / 100.00% (Phase 0 100.00% / 100.00%); `coverage-per-file.2026-12-03T02-36.md`. | reviewer read of `artifacts/python/coverage.json` | Already checked |
| 23 | AC-23 totals and changed lines | PASS | 94.36% line, 91.49% branch; `--changed-lines` 270 added lines plus the new module, FAIL count 0; `missing_lines` empty for all three files. | reviewer read of `coverage.json`; CI log | Already checked |
| 24 | AC-24 toolchain | PASS | `final-qc-python-static.2026-12-03T02-36.md`: Black 158 unchanged, Ruff passed, Pyright 0 errors; CI static job success. | `gh pr view 39 --json statusCheckRollup` | Already checked |
| 25 | AC-25 size and hygiene | PASS | Largest changed file 486 logical lines; `config/file-size-baseline.json`, `pyproject.toml`, `poetry.lock` not in the diff; added-line scan finds no prohibited token in code. | reviewer line count; added-line Grep | Already checked |
| 26 | AC-26 never-edited files and PR body | PASS | No listed file is in `git diff --name-status 16dd981..7525ac3`; the live PR body states the `mapping` property change (line 18) and the `auto_match` eviction change (line 19) under "Behavior and API Changes". | `gh pr view 39 --json body` | Checked in the working tree only; commit required |
| 27 | AC-27 CI green | PASS | Run 47021712811, `head_sha` `7525ac394ceb2a26731509282275df4c86916490`, conclusion `success`; five checks `SUCCESS` including `CI Required Gate`; evidence `evidence/qa-gates/ci-run.2026-12-03T02-43.md` (untracked). | `gh api repos/drmoisan/quicken_helper/actions/runs/47021712811`; `gh pr view 39` | Checked in the working tree only; commit required |
| 28 | US1-1 registry operations | PASS | Rows 1, 2, 5, 6, 7, 9. | as above | Already checked |
| 29 | US1-2 index lookups | PASS | Row 15. | as above | Already checked |
| 30 | US1-3 plain-data accessors | PASS | Row 16. | as above | Already checked |
| 31 | US1-4 isolated mapping | PASS | Row 17. | as above | Already checked |
| 32 | US1-5 pure module | PASS | Row 11. | as above | Already checked |
| 33 | US2-1 one-to-one enforcement | PASS | Rows 3, 4, 8. | as above | Already checked |
| 34 | US2-2 sequence tests | PASS | Row 10. | as above | Already checked |
| 35 | US2-3 `MatchSession` single store | PASS | Row 12. | as above | Already checked |
| 36 | US2-4 behavior unchanged | PASS | Rows 13, 14, 21. | as above | Already checked |
| 37 | US2-5 `CategoryMatchSession` store and setter | PASS | Rows 17, 18. | as above | Already checked |
| 38 | US2-6 eviction and rewrites | PASS | Rows 19, 20. | as above | Already checked |
| 39 | US2-7 quality gates | PASS | Rows 22 to 26. | as above | Checked in the working tree only; commit required |
| 40 | US2-8 CI green | PASS | Row 27. | as above | Checked in the working tree only; commit required |

---

## Summary

**Overall Feature Readiness:** PASS

Every acceptance criterion in both sources is met at the reviewed head, and the policy audit `policy-audit.2026-12-03T02-44.md` records no blocking finding.

**Criteria summary:**
- **PASS:** 40 criteria (27 spec, 13 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None.

**Assessment of the disclosed handling:**

- Scope revisions: each revision in spec `## Scope Revisions` is supported by the code at the head (reviewer Grep and reads: `DataSession` does not create or hold a `MatchSession`; `MergeTab._m_load` creates it in a baseline-listed file; no consumer recomputes pairings; `hypothesis` is absent from `pyproject.toml`; `CategoryMatchSession` has no production caller). The deferred items (reload preservation, `gid` propagation, `merge_tab.py` `list.index` lookups) are recorded in `evidence/other/follow-ups.2026-12-03T02-34.md`. Acceptable.
- Accepted behavior changes (`mapping` property, `auto_match` eviction) are specified, tested with fail-before evidence, and stated in the PR body.

**Recommended follow-up verification steps:**

1. Commit `evidence/qa-gates/ci-run.2026-12-03T02-43.md`, the follow-up draft or entry, the working-tree check-offs in `spec.md` and `user-story.md`, and these review records, and confirm CI on the resulting head before merge.
2. Update the PR body `## Verification` section, which still states that CI has not run.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** may be checked off in the authoritative source files where not already checked.
- No criterion is PARTIAL, FAIL, or UNVERIFIED.

Newly checked off by this review: none. AC-1 to AC-25 and the corresponding user-story items are checked in the committed head. AC-26, AC-27, the Definition of Done, and the remaining user-story items are already checked in the working tree (AC-27 is the CI-dependent check-off made by the orchestrator run after the CI green gate); this review verified CI and the PR body independently and confirms them. The check-offs must be committed. This review did not edit criterion text.

### AC Status Summary

- Source: `.dev/active/0038-phase-12-cross-reference-registry/spec.md`, `.dev/active/0038-phase-12-cross-reference-registry/user-story.md`
- Total AC items: 40 (27 spec, 13 user story)
- Checked off (delivered): 40 (some in the working tree only)
- Remaining (unchecked): 0
- Items remaining: None.

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0038-phase-12-cross-reference-registry/spec.md` | 27 | 27 | 0 | Checkbox-backed. AC-26 and AC-27 check-offs uncommitted. |
| `.dev/active/0038-phase-12-cross-reference-registry/user-story.md` | 13 | 13 | 0 | Checkbox-backed. Two check-offs uncommitted. |
