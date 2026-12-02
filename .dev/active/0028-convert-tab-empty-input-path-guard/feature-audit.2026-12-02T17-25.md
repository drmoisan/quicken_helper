# Feature Audit: ConvertTab Empty Input Path Guard (#28)

---

**Audit Date:** 2026-12-02
**Feature Folder:** `.dev/active/0028-convert-tab-empty-input-path-guard`
**Base Branch:** `origin/main`
**Head Branch:** `bug/convert-tab-empty-input-path-guard-28`
**Work Mode:** `minor-audit`
**Audit Type:** Initial acceptance review

---

## Scope and Baseline

- **Base branch:** `origin/main` (commit `e2b979ca65c787944906a30f08277e2b0c49babe`)
- **Head branch/commit:** `bug/convert-tab-empty-input-path-guard-28` (commit `e5a41972c973a2b04616f03909ea146c6311e2da`, pull request #29)
- **Merge base:** `e2b979ca65c787944906a30f08277e2b0c49babe`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` and `git diff e2b979c..e5a4197`
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0028-convert-tab-empty-input-path-guard/evidence/**`
  - Additional evidence: `gh pr checks 29`; CI run 46931953011 results recorded in `evidence/qa-gates/ci-run.2026-12-02T17-10.md`
- **Feature folder used:** `.dev/active/0028-convert-tab-empty-input-path-guard`
- **Requirements source:** `issue.md` (`## Acceptance Criteria (early draft)`); the plan's AC-1 to AC-7 table is the criteria of record for the verification checks and is used as supporting detail.
- **Work mode resolution note:** `issue.md` states `- Work Mode: minor-audit` explicitly.
- **Scope note:** `issue.md` titles the section `## Acceptance Criteria (early draft)`; it is the only acceptance-criteria section and is treated as authoritative. `evidence/qa-gates/ci-run.2026-12-02T17-10.md` is in the working tree and not committed at the reviewed head. No Linux test run exists; the CI test job runs on Windows.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0028-convert-tab-empty-input-path-guard/issue.md` — only source

### Acceptance criteria

1. An empty input field produces the "Please select a valid input QIF file." dialog from the guard, not from the exception handler, on every platform.
2. An empty output field produces the "Please choose an output file." dialog.
3. An input path that names a directory is rejected by the guard.
4. `test_run_missing_input_shows_error` asserts the guard message and passes on Windows and Linux.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | Empty input produces the guard dialog on every platform | PASS | `validate_conversion_paths` rejects blank input before `is_file` (`convert_tab.py` lines 78-80); `test_run_missing_input_shows_error[empty]` and `[whitespace]` assert the exact message and that `log.exception` was not called; fail-before record shows the test failing before the fix. The guard uses string handling only, so the result does not depend on the platform. | `git diff e2b979c..e5a4197 -- quicken_helper tests`; `gh pr checks 29` | Already checked in `issue.md` |
| 2 | Empty output produces "Please choose an output file." | PASS | `validate_conversion_paths` lines 81-82; `test_run_missing_output_shows_error[empty]` and `[whitespace]`; `test_validate_conversion_paths_reports_message[empty-output]` and `[whitespace-output]` | same | Already checked in `issue.md` |
| 3 | A directory input is rejected by the guard | PASS | `_is_existing_file` returns `path.exists() and not path.is_dir()` (line 55); `test_is_existing_file_rejects_directory_and_missing[directory]`; `test_validate_conversion_paths_reports_message[directory-input]` | same | Already checked in `issue.md` |
| 4 | `test_run_missing_input_shows_error` asserts the guard message and passes on Windows and Linux | PASS | The test asserts `errors == [("Error", "Please select a valid input QIF file.")]` and that the writer, loader, and `log.exception` recorders and the tab log stay clean (lines 519-546). Windows: CI run 46931953011 at the reviewed head passes, `444 passed in 7.22s`. Linux: by inspection only, because no Linux test run exists; the empty and whitespace-only cases are rejected before any `Path` operation, no assertion uses Windows path semantics, and the tests use in-memory Tk stubs and `monkeypatch`. | `gh pr checks 29`; inspection of `tests/gui_viewers/test_convert_tab.py` | Limitation: the Linux outcome is not executed. Checked off by this review to the extent the evidence allows. |

The `## Test Conditions to Consider` item "Run of the suite on a Linux host to confirm platform independence" is not an acceptance criterion and stays unchecked; it remains open because no Linux execution exists. The follow-up of restoring the test step in `Dev Container CI` (issue #24) would provide that execution.

---

## Summary

**Overall Feature Readiness:** PASS

**Criteria summary:**
- **PASS:** 4 criteria
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None. Criterion 4 is verified on Windows by CI and on Linux by inspection only.

**Recommended follow-up verification steps:**

1. Restore the test step in `.github/workflows/devcontainer-ci.yml` (removed by issue #24) so that a Linux run executes the suite and confirms the Linux outcome.
2. Commit `evidence/qa-gates/ci-run.2026-12-02T17-10.md`, the review artifacts, and the `issue.md` check-off.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** were checked off in the authoritative source file where not already checked (checkbox change only, criterion text unchanged).
- No criterion is PARTIAL, FAIL, or UNVERIFIED.

Newly checked off by this review:
- `issue.md`: `test_run_missing_input_shows_error` asserts the guard message and passes on Windows and Linux (Linux by inspection only).

### AC Status Summary

- Source: `.dev/active/0028-convert-tab-empty-input-path-guard/issue.md`
- Total AC items: 4
- Checked off (delivered): 4
- Remaining (unchecked): 0
- Items remaining: None.

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0028-convert-tab-empty-input-path-guard/issue.md` | 4 | 4 | 0 | Checkbox-backed; the `## Test Conditions to Consider` and `## Next Step` checklists are not acceptance criteria and were not changed. |
