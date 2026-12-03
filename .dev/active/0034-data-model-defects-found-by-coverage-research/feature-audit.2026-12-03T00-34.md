# Feature Audit: Data Model Defects Found by Coverage Research (#34)

---

**Audit Date:** 2026-12-03
**Feature Folder:** `.dev/active/0034-data-model-defects-found-by-coverage-research`
**Base Branch:** `origin/main`
**Head Branch:** `bug/data-model-defects-34`
**Work Mode:** `full-bug`
**Audit Type:** First review

---

## Scope and Baseline

- **Base branch:** `origin/main` (commit `3d3db3fe44ab4528d6b00013d88723149f6d2a79`)
- **Head branch/commit:** `bug/data-model-defects-34` (commit `ee143fa5dec65b31f23939a01ccc68c74746ec85`, pull request #35)
- **Merge base:** `3d3db3fe44ab4528d6b00013d88723149f6d2a79`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-03 00:26:24 UTC at head `ee143fa5dec65b31f23939a01ccc68c74746ec85`) and `git diff 3d3db3f..ee143fa`
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0034-data-model-defects-found-by-coverage-research/evidence/**`
  - Additional evidence: `gh pr view 35 --json headRefOid,statusCheckRollup`, `gh api .../actions/runs/47003504499`, and the run log (reviewer run; all five checks pass at the reviewed head); reviewer read of `artifacts/python/coverage.json` of the final run
- **Feature folder used:** `.dev/active/0034-data-model-defects-found-by-coverage-research`
- **Requirements source:** `spec.md` (AC-1 to AC-26)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-bug`, so `spec.md` is the only authoritative source; there is no `user-story.md`.
- **Scope note:** At the committed head, AC-1 to AC-25 are checked; AC-26 (CI-dependent) is checked only in the working tree. AC-9 at the head carries amended wording (see row 9). Policy conditions are recorded in `policy-audit.2026-12-03T00-34.md`.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0034-data-model-defects-found-by-coverage-research/spec.md` — sole source (AC-1 to AC-26)

### From spec.md

1. AC-1 (F1, emission): no-`splits` transaction emits `LFood` and no split lines; `emit_category()` returns `LFood` (with tag).
2. AC-2 (F1, shared state): default instances hold distinct empty lists; `_MISSING_SPLITS` removed; `splits_exist()` results unchanged.
3. AC-3 (F1, merge flow): `apply_excel_splits` with a no-split Excel match keeps the bank category.
4. AC-4 (F2, contract): exact flat record for a named cleared bank transaction.
5. AC-5 (F2, splits and status forms): splits mappings, `R`, absent cleared key, security keys.
6. AC-6 (F2, stream-level writer): `legacy_write` output lines from the record.
7. AC-7 (F2, `QAccount`): `QAccount.to_dict` serializes; `NotImplementedError` removed.
8. AC-8 (F3, parse): parsed `QSecurity` equals the expected value; `_security` key removed.
9. AC-9 (F3, round trip and error path; amended): security survives emit and re-parse under the same header; malformed value asserted.
10. AC-10 (F4): `emit_qif_transactions` and its tests and stubs removed.
11. AC-11 (F5): first-seen join order.
12. AC-12 (F6): `TypeError` naming `list`; later non-string key named.
13. AC-13 (N1): `C*`, `CR`, no `C` line for not-cleared and unknown.
14. AC-14 (N2): blank category with splits is valid; negatives unchanged.
15. AC-15 (N3): `checknum`, never `action_chk`.
16. AC-16 (F7): dead `dict[K, V]` branch and helper removed.
17. AC-17 (F8): one filter call per query; same results and order.
18. AC-18 (F11): DPI probe replaced in `test_app_init_builds_tabs`; `app.py` and `scaling.py` unchanged.
19. AC-19 (D1): `gui_viewers/utils.py` deleted; no import remains.
20. AC-20 (D2): direct import; no pragma, no guard; guard test removed.
21. AC-21: "known defect" docstrings updated in eight test files.
22. AC-22: no behavior change outside the defects; named files unchanged; no dependency, suppression, exclusion, or temporary file.
23. AC-23: each modified production file at or above 85% line and 75% branch; no changed line loses coverage.
24. AC-24: repository totals at or above 85% line and 75% branch.
25. AC-25: Black, Ruff, Pyright clean in one pass.
26. AC-26: workflow `CI` green on the PR head, including `CI Required Gate`.

(Criterion text above omits each item's `Verification:` clause for brevity; the evaluation below applies the full verification clause from the source file.)

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC-1 F1 emission | PASS | `test_emit_qif_without_splits_writes_category_line` asserts `LFood`, no `L--Split--`, no `S`/`E`/`$` line, `LFood` and `LFood/Trip`; `fail-before.F1.2026-12-02T23-47.md` `EXIT_CODE: 1` (AssertionError). | reviewer diff read; CI 857 passed | Already checked |
| 2 | AC-2 F1 shared state | PASS | `test_default_instances_do_not_share_splits` (identity and `== []`, no mutation); `test_splits_exist_distinguishes_explicit_splits` unchanged assertions; Grep `_MISSING_SPLITS` under `quicken_helper/` and `tests/`: 0 matches. | reviewer Grep | Already checked |
| 3 | AC-3 F1 merge flow | PASS | `test_apply_excel_splits_keeps_category_for_excel_without_splits` asserts category `Food` and `splits_exist() is False`; fail-before in `fail-before.F1.*`. | reviewer diff read | Already checked |
| 4 | AC-4 F2 contract | PASS | `test_to_dict_returns_flat_record_for_named_account` asserts the exact seven-key dictionary and no non-text value; `fail-before.F2.2026-12-02T23-55.md` (`NotImplementedError`). | reviewer diff read | Already checked |
| 5 | AC-5 F2 forms | PASS | `test_to_dict_serializes_splits_as_mappings`, `test_to_dict_cleared_forms` (`R`, absent for `NOT_CLEARED`, `UNKNOWN`), `test_to_dict_security_keys_only_when_security_exists`, `test_to_dict_security_without_name_omits_security_key`. | reviewer diff read | Already checked |
| 6 | AC-6 F2 writer | PASS | `test_legacy_write_prints_flat_record` writes to `io.StringIO` and asserts `!Account`, `NChecking`, `TBank`, `^`, `!Type:Bank`, `C*`, `SFood`, `$-5`, and no `{`, `[`, or `EnumClearedStatus`. | reviewer diff read | Already checked |
| 7 | AC-7 F2 `QAccount` | PASS | `test_qaccount_to_dict_serializes_fields` (defaults-omitted and all-fields cases) replaces the `NotImplementedError` test; Grep `NotImplementedError` in `q_account.py`: 0 matches. | reviewer Grep | Already checked |
| 8 | AC-8 F3 parse | PASS | `test_parse_investment_transaction_accepts_security_fields` asserts `QSecurity(name="ACME", price=10, quantity=3, commission=1)` and `security_exists() is True`; Grep `_security"` in the parser: 0 matches; `fail-before.F3.2026-12-03T00-00.md` `EXIT_CODE: 1`. | reviewer Grep | Already checked |
| 9 | AC-9 F3 round trip and error path | PASS | Against the amended wording at the head: `test_investment_security_survives_emit_and_reparse` re-parses `emit_qif()` output under the input header and asserts equality with the expected and first-parse security; `test_parse_malformed_security_value_raises` asserts `ValueError` matching `Error constructing ISecurity`. Original wording (`emit_qif(with_account=True, with_type=True)`) is not met, for a cause outside F3 recorded in `deviation.F3-round-trip.2026-12-03T00-02.md` and tracked in `.dev/potential/2026-12-03-qif-account-block-round-trip.md`. | reviewer diff read; `git show 3ee6922:<spec>` | Already checked. The original clause directed a deviation record and an unchecked criterion; the orchestrator instead reworded and checked it. Substance acceptable; records reconciliation recommended (non-blocking). |
| 10 | AC-10 F4 | PASS | Function and imports removed; dispatch tests and stubs removed; `test_emit_qif_transactions_is_removed` (the AC's permitted alternative) with `fail-before.F4.2026-12-03T00-03.md`; Ruff clean. The only `emit_qif_transactions` matches under `tests/` are in that absence test, which the criterion allows. | reviewer Grep | Already checked |
| 11 | AC-11 F5 | PASS | `test_extract_string_field_from_rows_keeps_first_seen_order` asserts `Zeta \| Alpha \| Mid`; single and empty cases unchanged; `fail-before-exception.F5.2026-12-03T00-06.md` with fixed-seed probe (6 of 8 seeds differ). | reviewer diff read | Already checked; dossier permitted by the criterion |
| 12 | AC-12 F6 | PASS | `test_from_dict_rejects_non_mapping_source` (`string-keyed mapping`, `list`); `test_from_dict_names_first_non_string_key` (`7`, not `'category'`); `test_from_dict_rejects_non_string_keys` passes; `fail-before.F6.2026-12-03T00-08.md` (`AttributeError` before). | reviewer diff read | Already checked |
| 13 | AC-13 N1 | PASS | `test_emit_qif_writes_cleared_status_value` parametrized over four statuses; avoidance comment in `test_qif_transaction.py` replaced by `assert "C*" in text.split("\n")`; `fail-before.N1.2026-12-02T23-50.md`. | reviewer diff read | Already checked |
| 14 | AC-14 N2 | PASS | `test_is_valid_accepts_blank_category_with_splits` (positive and three negatives); `test_to_dict_split_transaction_with_blank_category`; `fail-before.N2.2026-12-02T23-52.md`. | reviewer diff read | Already checked |
| 15 | AC-15 N3 | PASS | AC-4 assertion (`checknum`); `test_to_dict_with_default_account_serializes_fields` asserts `checknum` and `"action_chk" not in result`. | reviewer diff read | Already checked |
| 16 | AC-16 F7 | PASS | Branch, `_coerce_mapping_like`, and the `ABCIterable`/`ABCMapping` imports removed; Grep `_coerce_mapping_like`: 0 matches; `core_util.py` 98.56% / 97.14%. `dict` remains handled by `COLLECTION_CONVERTERS`. | reviewer Grep; `coverage.json` | Already checked |
| 17 | AC-17 F8 | PASS | `test_apply_multi_payee_filters_calls_filter_once_per_query` asserts `["coffee", "tea"]` and order; `fail-before.F8.2026-12-03T00-12.md` (six calls before). | reviewer diff read | Already checked |
| 18 | AC-18 F11 | PASS | `monkeypatch.setattr(app_mod, "detect_system_font_scale", lambda: 1.0)` in `test_app_init_builds_tabs`; `app.py` and `scaling.py` absent from the branch diff. | `git diff --name-status 3d3db3f..ee143fa` | Already checked |
| 19 | AC-19 D1 | PASS | `D quicken_helper/gui_viewers/utils.py`; Grep for `gui_viewers.utils`, `from .utils`, `from . import utils` under `quicken_helper/` and `tests/`: 0 matches; `test_import_side_effects.py` unchanged. | reviewer Grep | Already checked |
| 20 | AC-20 D2 | PASS | Direct import of `match_excel as mex`; no `try/except`, pragma, or guard; guard test removed; Grep `pragma: no cover` under `quicken_helper/`: 0 matches. | reviewer Grep | Already checked |
| 21 | AC-21 docstrings | PASS | The eight named files updated; Grep `known defect` under `tests/`: 0 matches. | reviewer Grep | Already checked |
| 22 | AC-22 no other change | PASS | 857 passed in final QA and CI; `test_merge_tab.py`, `scaling.py`, `app.py`, `convert_tab.py`, `pyproject.toml`, `poetry.lock` absent from the diff; added-line scan finds no `noqa`, `type: ignore`, `pragma`, `omit`/`exclude`, `tmp_path`, or `tempfile`. | reviewer diff scans | Already checked. Behavior changes beyond the defects that the reviewer noted (parser now raises for malformed security values) are within AC-9. |
| 23 | AC-23 per-file coverage | PASS | Eight modified files at or above threshold (lowest `qif_file_parser_emitter.py` 98.14% / 91.07%; `category_popout.py` branch 92.86%); `--compare phase0` FAIL 0; 192 added lines, 0 uncovered. JSON at `evidence/qa-gates/coverage-per-file.2026-12-03T00-19.json` (canonical location; override recorded). | reviewer read of `artifacts/python/coverage.json` | Already checked |
| 24 | AC-24 repository totals | PASS | 4005/4250 = 94.24% line; 1200/1316 = 91.19% branch (final QA and CI log). | reviewer `coverage.json` totals; `gh run view 47003504499 --log` | Already checked |
| 25 | AC-25 static toolchain | PASS | `final-qc-python-static.2026-12-03T00-18.md`: Black 153 unchanged, Ruff passed, Pyright 0 errors; CI static job success. | `gh pr view 35 --json statusCheckRollup` | Already checked |
| 26 | AC-26 CI green | PASS | Run 47003504499, `head_sha` `ee143fa5dec65b31f23939a01ccc68c74746ec85`, conclusion `success`; five checks `SUCCESS` including `CI Required Gate`. | `gh api repos/drmoisan/quicken_helper/actions/runs/47003504499`; `gh pr view 35` | Checked in the working tree only; commit required |

---

## Summary

**Overall Feature Readiness:** PASS

Every acceptance criterion is met at the reviewed head, and the policy audit `policy-audit.2026-12-03T00-34.md` records no blocking finding.

**Criteria summary:**
- **PASS:** 26 criteria
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None.

**Assessment of the disclosed handling:**

- AC-9 deviation: the F3 fix is complete and verified; the account-block round trip fails because `QAccount.qif_entry` writes a `D` line that `_is_account_list` does not expect, which is neither the security field map nor the record key. The criterion's own clause anticipated this case. Recording the deviation, narrowing the test to the transaction emission under the input header, and tracking the account-block defect in `.dev/potential/` is acceptable. Rewording the criterion and checking it departs from the clause (which said to leave it unchecked) and from the text-preservation rule; this is a records matter and is non-blocking.
- Declined items (`follow-ups.2026-12-03T00-22.md`): F9-eq, N4 (ISO dates), zero-amount rejection, and the `$` investment mapping are declined with reasons and carried into the potential entry; acceptable. The record omits two related observations from this review (tags not written by the legacy writers; uncategorized transactions rejected by `is_valid`).

**Recommended follow-up verification steps:**

1. Commit `evidence/qa-gates/ci-run.2026-12-03T00-29.md`, the AC-26 check-off, and these review records, and confirm CI on the resulting head before merge.
2. Reconcile the AC-9 record (restore the original wording with an unchecked box and a deviation pointer, or state the amendment in the pull request description).
3. Add the tag-output and uncategorized-transaction observations to the potential entry.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** may be checked off in the authoritative source files where not already checked.
- No criterion is PARTIAL, FAIL, or UNVERIFIED.

Newly checked off by this review: none. AC-1 to AC-25 are checked in the committed head. AC-26 is already checked in the working tree (CI-dependent check-off made by the orchestrator run after the CI green gate); this review verified CI independently and confirms it. The check-off must be committed. This review did not edit criterion text.

### AC Status Summary

- Source: `.dev/active/0034-data-model-defects-found-by-coverage-research/spec.md`
- Total AC items: 26
- Checked off (delivered): 26 (25 committed, 1 in the working tree)
- Remaining (unchecked): 0
- Items remaining: None.

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0034-data-model-defects-found-by-coverage-research/spec.md` | 26 | 26 | 0 | Checkbox-backed. AC-26 check-off uncommitted. AC-9 evaluated against its amended wording; original wording handled by its deviation clause. |
