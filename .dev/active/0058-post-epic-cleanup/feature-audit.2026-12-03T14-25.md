# Feature Audit: Post-Epic Cleanup (#58)

---

**Audit Date:** 2026-12-03
**Feature Folder:** `.dev/active/0058-post-epic-cleanup`
**Base Branch:** `origin/main`
**Head Branch:** `feature/post-epic-cleanup-58`
**Work Mode:** `full-feature`
**Audit Type:** Initial audit after the pull-request CI run

---

## Scope and Baseline

- **Base branch:** `origin/main` (resolved `a5ae25e3a8d30cdc744ed8b5644f3babcd138dbe`; pull request 59 targets `main`)
- **Head branch/commit:** `feature/post-epic-cleanup-58` (commit `04bfc2c4d50ad1d3dac611eaaf6e37df5f27e802`; equal to the pull request head)
- **Merge base:** `a5ae25e3a8d30cdc744ed8b5644f3babcd138dbe`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated at head `04bfc2c4d50ad1d3dac611eaaf6e37df5f27e802`, merge base above) and `git diff origin/main...HEAD` (78 paths)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0058-post-epic-cleanup/evidence/**`, including `evidence/qa-gates/ci-run.2026-12-03T14-22.md` and `evidence/other/pr-body.2026-12-03T14-22.md`
  - Additional evidence: reviewer `gh pr view 59 --json headRefOid,baseRefName,state` (head `04bfc2c`, base `main`, open); `gh pr checks 59` (seven checks `pass`); `gh api repos/<owner>/quicken_helper/dependency-graph/sbom` (HTTP 404); per-file figures from `artifacts/python/coverage.json` and `artifacts/typescript/coverage/coverage-summary.json`; logical line counts of every changed covered file
- **Feature folder used:** `.dev/active/0058-post-epic-cleanup`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (AC1 to AC26) and `user-story.md` `## Acceptance Criteria` (9 criteria, U1 to U9 in source order)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources.
- **Scope note:** AC19, AC20, AC26, and U8 depend on the pull-request CI run. That run succeeded in every check on the reviewed head. The delegation directs this review to check them off when the CI evidence supports them; the check-off is committed with the CI evidence records, and the S9 gate confirms the run on the final head.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0058-post-epic-cleanup/spec.md` — AC1 to AC26
- `.dev/active/0058-post-epic-cleanup/user-story.md` — U1 to U9 (numbered here in source order)

### From spec.md

1. AC1: fail-before test of the transfer overwrite recorded.
2. AC2: `test_transfer_guard.py` covers the listed predicate cases.
3. AC3: transfer category and transfer split line kept; return value equals skipped pairs.
4. AC4: non-transfer pair unchanged in behavior; transfer with no Excel splits not counted.
5. AC5: auto-match does not pair `Savings` with `[Savings]`; manual match succeeds.
6. AC6: `transfers_skipped` integer for `merged_qif`, `null` for `normalized_excel`; non-zero-count test.
7. AC7: schema and example updated; Python and TypeScript contract tests pass.
8. AC8: protocol version `1.0` unchanged in Python and TypeScript; reason in D4.
9. AC9: status-line suffix for numbers greater than 0; nothing for 0, absent, or non-number.
10. AC10: digit-only date text unchanged; other date forms as before.
11. AC11: CSV Tag and Labels columns; `-> None`; no `except Exception`.
12. AC12: `L--Split--` dropped with reason; parser emitter and `q_transaction.py` unchanged.
13. AC13: `PipelineStep` unknown role raises `ValueError` naming the role; valid roles construct.
14. AC14: Google-style docstrings on the named functions.
15. AC15: revised cancellation wording; no "always complete" text.
16. AC16: threshold step reads only the section and fails on a missing heading; `CLAUDE.md` unchanged.
17. AC17: `Verify poetry.lock is in sync` between `Cache virtualenv` and `Install dependencies`.
18. AC18: SBOM check recorded; job present or deferred according to the result.
19. AC19 [CI]: every `uses:` pinned to a 40-character SHA; `Workflow lint` passes.
20. AC20 [CI]: every `CI` check including `CI Required Gate` succeeds on the pull-request head.
21. AC21: new or modified production files at or above 85% / 75%; no regression; no exclusion.
22. AC22: every changed file at or below 800 logical lines; no baseline entry.
23. AC23: tests deterministic, no temporary files, no waits, no network.
24. AC24: Python test basenames unique.
25. AC25: local toolchain clean in one pass.
26. AC26 [CI]: `quality-checks7 / Code Quality & Tests (3.13)` including `Enforce Python coverage thresholds` succeeds.

### From user-story.md

1. U1: fail-before test; transfer keeps category and splits after the fix.
2. U2: `session.save` reports the skipped count; status line shows it when greater than 0.
3. U3: non-transfer transactions merged as before.
4. U4: auto-match does not pair with a transfer name; manual match available.
5. U5: digit-only date text unchanged; CSV Tag and Labels hold the tag.
6. U6: unknown pipeline step role rejected at creation.
7. U7: each follow-up delivered with a test or recorded as dropped or deferred.
8. U8 [CI]: `Workflow lint` passes with SHA pins; dependency-review job present or recorded as deferred.
9. U9: coverage at or above 85% / 75% per new or modified production file, no exclusion.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC1 fail-before recorded | PASS | `regression-testing/transfer-overwrite-fail-before.2026-12-03T13-52.md`: EXIT_CODE 1, two assertion failures (`category overwritten: ''`, splits replaced). | file read | Already checked |
| 2 | AC2 predicate cases | PASS | Parameters `[Savings]`, ` [Savings] `, `[Savings]/Class`, `[a]`, `[]`, `[Savings`, `Savings`, `Food:[x]`, empty; `holds_transfer` at transaction level, split level, neither, and without splits. | test file read; final-QC pytest | Already checked |
| 3 | AC3 transfers kept; return value | PASS | `test_apply_keeps_transfer_category_and_splits` (same list object), `test_apply_keeps_transfer_split_line`, `test_apply_returns_skipped_transfer_count` (2 of 3). | test file read | Already checked |
| 4 | AC4 non-transfer as before; no-splits not counted | PASS | `test_apply_changes_non_transfer_pair_as_before` (both flag values), `test_apply_does_not_count_transfer_without_excel_splits`. | test file read | Already checked |
| 5 | AC5 auto-match exclusion; manual match | PASS | `test_auto_match_does_not_pair_transfer_name`, zero-threshold case, `test_manual_match_to_transfer_name_succeeds`. | test file read | Already checked |
| 6 | AC6 `transfers_skipped` integer or `null` | PASS | Handler tests assert `0` and `None`; `test_save_merged_reports_nonzero_transfer_count` asserts `2`. | test file read | Already checked |
| 7 | AC7 schema, example, both contract tests | PASS | Schema property and `required` entry; example `0`; Python and TypeScript contract tests pass locally and in CI. | `git diff` of `contracts/`; CI | Already checked |
| 8 | AC8 protocol version `1.0` | PASS | `quicken_helper/sidecar/__init__.py` and `desktop/shared/protocol/v1-methods.ts` not in the diff; D4 present; CI handshake requires `1.0`. | `git diff --stat origin/main...HEAD -- <both files>` (empty) | Already checked |
| 9 | AC9 status-line suffix | PASS | `rowFormat.test.ts` cases `2`, `1`, `0`, absent, `null`, text `"2"`; view test with `1` and `0`. | test file read | Already checked |
| 10 | AC10 digit-only date text | PASS | `test_legacy_write_keeps_digit_only_date_text` (`2`, `99999999`, padded); existing date-form test unchanged. | test file read | Already checked |
| 11 | AC11 CSV columns, annotations, handler | PASS | Tag and Labels tests; `-> None` on both writers; Pyright 0 errors; no `except Exception` in `csv_profiles.py`. | diff read; `final-qc-python-static` | Already checked |
| 12 | AC12 `L--Split--` dropped; files unchanged | PASS | Spec `## Out of Scope` records the reason; both files absent from the diff. | `git diff --stat origin/main...HEAD -- <both files>` (empty) | Already checked |
| 13 | AC13 role validation | PASS | `test_pipeline_step_rejects_unknown_role` (3 values), `test_pipeline_step_accepts_each_role`. | test file read | Already checked |
| 14 | AC14 docstrings | PASS | `ConversionRequest.__post_init__` gains `Returns:`; `load` and `write` gain `Args:` and `Returns:`; `write_merged` and `write_normalized` gain `Args:` and `Returns:`. | diff read (file check) | Already checked |
| 15 | AC15 cancellation wording | PASS | Both files carry the B6 wording; the "always complete" sentence is removed from both. | diff read | Already checked |
| 16 | AC16 threshold slice | PASS | Step slices from the heading to the next `## `, exits 1 with a message when the heading is missing; `CLAUDE.md` not in the diff; 5 of 5 scratch cases. | diff read; `threshold-step-check.2026-12-03T14-09.md` | Already checked |
| 17 | AC17 step order | PASS | `ci.yml` lines 83-93: `Cache virtualenv`, `Verify poetry.lock is in sync`, `Install dependencies`. | file read | Already checked |
| 18 | AC18 SBOM check; defer branch | PASS | Precheck record EXIT_CODE 1 (HTTP 404) before the workflow change; no job added; deferral recorded with output. Reviewer re-run: HTTP 404. | `gh api .../dependency-graph/sbom` | Already checked |
| 19 | AC19 [CI] SHA pins; `Workflow lint` | PASS | Every `uses:` reference in `.github/workflows/` carries a 40-hex SHA (reviewer `git grep`); `Workflow lint` pass on pull request 59 at `04bfc2c`. | `git grep -nE 'uses:' HEAD -- .github/workflows`; `gh pr checks 59` | Newly checked off |
| 20 | AC20 [CI] all `CI` checks | PASS | All seven checks pass on the pull-request head, including `CI Required Gate`; no dependency-review job was added (defer branch), so its sub-clause does not apply. | `gh pr checks 59`; `gh pr view 59 --json headRefOid` | Newly checked off |
| 21 | AC21 per-file coverage | PASS | Lowest modified file `qif_writer.py` 98.35% / 96.36%; new file 100% / 100%; `rowFormat.ts` 100% / 100%; `--compare-all` 0 FAIL; `pyproject.toml` and `jest.config.cjs` not in the diff. | `coverage.json`; `coverage-summary.json`; `coverage-per-file.2026-12-03T14-13.md` | Already checked |
| 22 | AC22 file size | PASS | Largest changed covered file 641 logical lines; baseline file not in the diff. | `@(Get-Content -LiteralPath <path>).Count` per file | Already checked |
| 23 | AC23 deterministic tests | PASS | No temporary file, wait, wall-clock read, or network in added test lines; fake timers in the TSX test. | Grep of added lines | Already checked |
| 24 | AC24 unique basenames | PASS | `git ls-files 'tests/**/test_*.py'` basenames: no duplicate. | reviewer run | Already checked |
| 25 | AC25 local toolchain | PASS | Final-QC static, pytest, and Jest records exit 0 in one pass. | final-QC records | Already checked |
| 26 | AC26 [CI] Python test job | PASS | `quality-checks7 / Code Quality & Tests (3.13)` pass on pull request 59 at `04bfc2c`; the job contains the threshold step, and a failing step fails the job. | `gh pr checks 59` | Newly checked off |
| 27-33 | U1 to U7 | PASS | Same evidence as AC1-AC5, AC6 and AC9, AC4, AC5, AC10 and AC11, AC13, and AC12/AC18 with `follow-ups.2026-12-03T14-13.md`. | as above | Already checked |
| 34 | U8 [CI] `Workflow lint` with pins; dependency-review job present or deferred | PASS | As AC18 and AC19. | `gh pr checks 59`; precheck record | Newly checked off |
| 35 | U9 coverage | PASS | As AC21. | as above | Already checked |

---

## Summary

**Overall Feature Readiness:** PASS. Every criterion in both sources is verified.

**Criteria summary:**
- **PASS:** 35 criteria (26 spec, 9 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None.

**Assessment of the disclosed handling:**

- Dependency-review job deferred on a recorded HTTP 404, re-confirmed by the reviewer: matches the defer branch of B6 and D11.
- `L--Split--` dropped with a recorded reason: matches AC12.
- Deferred follow-ups (13 entries) each carry a reason in `follow-ups.2026-12-03T14-13.md`.

**Recommended follow-up verification steps:**

1. Commit the check-off edits, `ci-run.2026-12-03T14-22.md`, `pr-body.2026-12-03T14-22.md`, and these review records to the pull request branch.
2. At the S9 CI green gate, confirm the run on the final head.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules and the delegation:
- AC1 to AC18 and AC21 to AC25 in `spec.md`, and U1 to U7 and U9 in `user-story.md`, were already checked at the committed head; this review re-verified them.
- Newly checked off by this review, on the evidence of the pull-request CI run at the reviewed head: `spec.md` AC19, AC20, and AC26, and `user-story.md` U8 ("The `CI` workflow passes `Workflow lint` with every action reference pinned to a commit SHA, and the dependency-review job is present or recorded as deferred according to the recorded dependency-graph check (checked after the pull-request CI run)."). Only `- [ ]` was changed to `- [x]`; the criterion text is unchanged.
- No criterion remains unchecked.

### AC Status Summary

- Source: `.dev/active/0058-post-epic-cleanup/spec.md`, `.dev/active/0058-post-epic-cleanup/user-story.md`
- Total AC items: 35 (26 spec, 9 user story)
- Checked off (delivered): 35 (26 spec, 9 user story)
- Remaining (unchecked): 0
- Items remaining: none

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0058-post-epic-cleanup/spec.md` | 26 | 26 | 0 | AC19, AC20, AC26 checked off by this review. The `## Definition of Done` and `## Seeded Test Conditions` checklists are not acceptance criteria and were not edited. |
| `.dev/active/0058-post-epic-cleanup/user-story.md` | 9 | 9 | 0 | U8 checked off by this review. |
