# Feature Audit: QIF Account Block Round Trip (#36)

---

**Audit Date:** 2026-12-03
**Feature Folder:** `.dev/active/0036-qif-account-block-round-trip`
**Base Branch:** `origin/main`
**Head Branch:** `bug/qif-account-block-round-trip-36`
**Work Mode:** `full-bug`
**Audit Type:** First review

---

## Scope and Baseline

- **Base branch:** `origin/main` (commit `d0be7ed8473c065208ff5795942e2c86ed9441bf`)
- **Head branch/commit:** `bug/qif-account-block-round-trip-36` (commit `9d6cfc3a92fa8878b700dfdf607995e42bdcbc68`, pull request #37)
- **Merge base:** `d0be7ed8473c065208ff5795942e2c86ed9441bf`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-03 01:41:19 UTC at head `9d6cfc3a92fa8878b700dfdf607995e42bdcbc68`) and `git diff d0be7ed..9d6cfc3`
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0036-qif-account-block-round-trip/evidence/**`
  - Additional evidence: `gh pr view 37 --json headRefOid,statusCheckRollup`, `gh api .../actions/runs/47013836003`, and the run log (reviewer run; all five checks pass at the reviewed head); reviewer read of `artifacts/python/coverage.json` of the final run; reviewer in-memory probe of parser and writer edge inputs
- **Feature folder used:** `.dev/active/0036-qif-account-block-round-trip`
- **Requirements source:** `spec.md` (AC-1 to AC-17)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-bug`, so `spec.md` is the only authoritative source; there is no `user-story.md`. The checkboxes under `## Acceptance Criteria (early draft)` in `issue.md` are not acceptance criteria for this mode.
- **Scope note:** At the committed head, AC-1 to AC-16 are checked; AC-17 (CI-dependent) is checked only in the working tree. Policy conditions are recorded in `policy-audit.2026-12-03T01-47.md`.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0036-qif-account-block-round-trip/spec.md` — sole source (AC-1 to AC-17)

### From spec.md

1. AC-1: restored `test_investment_security_survives_emit_and_reparse` in the `with_account=True, with_type=True` form; one transaction, `reparsed[0] == first`, equal security.
2. AC-2: bank round trip with description, cleared status, payee, memo, tag, and splits.
3. AC-3: `QuickenFile.emit_transactions` with two accounts, re-parsed with counts and accounts.
4. AC-4: classification rows for single account blocks with optional lines, lower-case header, and other register types.
5. AC-5: account-list rows stay `"Account"`, including the offset-4 `!Type:Cat` row.
6. AC-6: realistic full file with an `!Option:AutoSwitch` list and one register block.
7. AC-7: named existing tests pass unmodified; `q_account.py` unchanged.
8. AC-8: `legacy_write` date matrix; CSV unit test asserts `D01/02/2025`.
9. AC-9: `LFood/Trip`, `L/Trip`, `SFood/Trip`, and write-then-parse tag check.
10. AC-10: `is_valid` date-only rule; uncategorized zero-amount `to_dict`; sentinel `ValueError` message; docstrings.
11. AC-11: Merge-shaped `ExcelSplit` record exact text through `legacy_write`.
12. AC-12: intentional test updates recorded; no other assertion removed or weakened.
13. AC-13: production changes limited to three files; named files unchanged.
14. AC-14: no dependency, exclusion, pragma, `noqa`, `type: ignore`, or file-creating test.
15. AC-15: per-file and total coverage at or above 85% line and 75% branch; no changed-line regression.
16. AC-16: Black, Ruff, Pyright clean and full suite passing in one pass; production files at or below 800 lines.
17. AC-17: workflow `CI` green on the PR head, including `CI Required Gate`.

(Criterion text above omits each item's `Verification:` clause for brevity; the evaluation below applies the full verification clause from the source file.)

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC-1 restored investment round trip | PASS | Test emits with `emit_qif(with_account=True, with_type=True)`, asserts `len == 1`, `reparsed[0] == first`, and the expected `QSecurity`; `fail-before.parser-ac1.2026-12-03T01-13.md` (re-parse count 0); `pass-after.parser.2026-12-03T01-27.md`. | reviewer diff read; CI 889 passed | Already checked |
| 2 | AC-2 bank round trip | PASS | `test_bank_round_trip_through_account_block` (description `Main account`, `C*`, payee, memo, `/Trip`, two splits); fail-before in `fail-before.parser.2026-12-03T01-26.md`. The input category is `L--Split--/Trip` because `emit_category` writes that for a split transaction; recorded as follow-up 10. | reviewer diff read | Already checked |
| 3 | AC-3 two-account emit | PASS | `test_emit_transactions_two_accounts_reparse` asserts 3 parsed and account names `["Checking", "Checking", "Card"]`; fail-before count 0. | reviewer diff read | Already checked |
| 4 | AC-4 classification rows | PASS | Ten rows including the `n-t-control`; nine rows fail before, all pass after (`fail-before.parser.*`, `pass-after.parser.*`). | reviewer diff read | Already checked |
| 5 | AC-5 account lists | PASS | Eight rows; seven labeled `-control` pass before; `one-record-cat-offset-4` fails before and passes after. Reviewer probe adds `!Type:Memorized` after one record (stays `Account`). | reviewer probe | Already checked |
| 6 | AC-6 realistic file | PASS | `test_parse_full_file_with_account_list_and_register` asserts `["Checking", "Card"]` accounts and two transactions; fail-before shows the register block read as a third list account. | reviewer diff read | Already checked |
| 7 | AC-7 unchanged tests | PASS | `final-qc-pytest.2026-12-03T01-35.md` (889 passed, named tests included); `scope-check.2026-12-03T01-37.md` (never-edited path diff empty); `q_account.py` absent from `git diff --name-status d0be7ed..9d6cfc3`. | `git diff --name-status` (reviewer) | Already checked |
| 8 | AC-8 writer dates | PASS | `test_legacy_write_normalizes_date` five rows; `iso-text`, `quicken-two-digit-year`, `date-object` fail before; `test_qif_to_csv_unit.py` asserts `D01/02/2025`; before and after writer text recorded. | reviewer diff read | Already checked. Digit-only and out-of-range inputs are outside the criterion (code review, Minor). |
| 9 | AC-9 writer tags | PASS | `LFood/Trip`, `L/Trip`, `SFood/Trip` rows and `test_legacy_write_tags_survive_reparse` (transaction and split tags read back); all fail before. | reviewer diff read | Already checked |
| 10 | AC-10 validity rule | PASS | `is_valid` returns `self.date != _MISSING_DATE`; `test_to_dict_accepts_uncategorized_zero_amount` asserts `category == ""` and `amount == "0"`; `test_to_dict_rejects_invalid_transaction` matches `Must have a date`; docstring and `Raises:` text read by the reviewer. `fail-before.is-valid.*`, `pass-after.is-valid.*`. | reviewer diff read; Grep `is_valid(` under `quicken_helper/` | Already checked. Only production caller is `to_dict`; no consumer relied on the old rejection. |
| 11 | AC-11 Merge-shaped record | PASS | `test_legacy_write_merge_shaped_excel_split` asserts exact text with `D01/02/2025`, `SFood/Trip`, `$-5`, no `E` line, no rationale. | reviewer diff read | Already checked |
| 12 | AC-12 intentional updates | PASS | `intentional-test-updates.2026-12-03T01-38.md` lists four updates with behavior change and fail-before; reviewer diff of the four files shows no other changed assertion. | `git diff d0be7ed..9d6cfc3 -- tests/` | Already checked |
| 13 | AC-13 production scope | PASS | Three production files modified; `test_merge_tab.py`, `merge_tab.py`, `scaling.py`, `app.py`, `convert_tab.py` absent from the diff. | `git diff --name-status d0be7ed..9d6cfc3` | Already checked |
| 14 | AC-14 no dependency or suppression | PASS | `pyproject.toml` and `poetry.lock` absent from the diff; added-line scan finds no `noqa`, `type: ignore`, `pragma`, `omit`/`exclude`, `tmp_path`, `tempfile`, or `open(`. | `git diff -U0 d0be7ed..9d6cfc3 -- quicken_helper tests` | Already checked |
| 15 | AC-15 coverage | PASS | `qif_file_parser_emitter.py` 98.20% / 91.53%; `q_transaction.py` 100% / 100%; `qif_writer.py` 98.33% / 96.23%; totals 94.26% / 91.33%; `--compare phase0` FAIL 0; 114 added lines, 0 uncovered. | reviewer read of `artifacts/python/coverage.json`; CI log | Already checked |
| 16 | AC-16 toolchain and size | PASS | `final-qc-python-static.2026-12-03T01-35.md` (Black 155 unchanged, Ruff passed, Pyright 0 errors); 889 passed; production files 634, 631, 334 logical lines. | reviewer line count; `gh pr view 37 --json statusCheckRollup` | Already checked |
| 17 | AC-17 CI green | PASS | Run 47013836003, `head_sha` `9d6cfc3a92fa8878b700dfdf607995e42bdcbc68`, conclusion `success`; five checks `SUCCESS` including `CI Required Gate`. Evidence file is `evidence/qa-gates/ci-run.2026-12-03T01-44.md` (the clause names `evidence/other/`). | `gh api repos/drmoisan/quicken_helper/actions/runs/47013836003`; `gh pr view 37` | Checked in the working tree only; commit required |

---

## Summary

**Overall Feature Readiness:** PASS

Every acceptance criterion is met at the reviewed head, and the policy audit `policy-audit.2026-12-03T01-47.md` records no blocking finding.

**Criteria summary:**
- **PASS:** 17 criteria
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None.

**Assessment of the disclosed handling:**

- Declined items (`follow-ups.2026-12-03T01-38.md`): item (d) and the CSV Tag and Labels columns are declined with reasons; seven spec follow-ups and one preflight follow-up (`emit_category` writes `L--Split--`) are recorded. Acceptable.
- Statements about Quicken export and import forms are labeled "general knowledge, not verified in repository" in the spec and follow-up record, are excluded from the acceptance conditions, and are not presented as verified in these review artifacts.
- The relaxed `is_valid` changes visible output (zero-amount and uncategorized transactions now written). The spec records this under `## Output Changes Visible to Users`; no in-repository consumer relied on the rejection.

**Recommended follow-up verification steps:**

1. Commit `evidence/qa-gates/ci-run.2026-12-03T01-44.md`, the AC-17 check-off, and these review records, and confirm CI on the resulting head before merge. Update or supersede `ac-verification.2026-12-03T01-39.md`, which lists AC-17 as pending.
2. Record the `_qif_date_text` digit-only and `OverflowError` edge, and the empty-account-record parse behavior, as follow-ups.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** may be checked off in the authoritative source files where not already checked.
- No criterion is PARTIAL, FAIL, or UNVERIFIED.

Newly checked off by this review: none. AC-1 to AC-16 are checked in the committed head. AC-17 is already checked in the working tree (CI-dependent check-off made by the orchestrator run after the CI green gate); this review verified CI independently and confirms it. The check-off must be committed. This review did not edit criterion text.

### AC Status Summary

- Source: `.dev/active/0036-qif-account-block-round-trip/spec.md`
- Total AC items: 17
- Checked off (delivered): 17 (16 committed, 1 in the working tree)
- Remaining (unchecked): 0
- Items remaining: None.

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0036-qif-account-block-round-trip/spec.md` | 17 | 17 | 0 | Checkbox-backed. AC-17 check-off uncommitted. |
