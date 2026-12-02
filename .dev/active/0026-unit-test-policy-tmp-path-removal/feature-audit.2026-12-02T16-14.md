# Feature Audit: Unit-Test Policy tmp_path Removal (#26)

---

**Audit Date:** 2026-12-02
**Feature Folder:** `.dev/active/0026-unit-test-policy-tmp-path-removal`
**Base Branch:** `origin/main`
**Head Branch:** `feature/unit-test-policy-tmp-path-removal-26`
**Work Mode:** `full-feature`
**Audit Type:** Initial acceptance review

---

## Scope and Baseline

- **Base branch:** `origin/main` (commit `11f97486dbd86608b293208d17339d391cc376fb`)
- **Head branch/commit:** `feature/unit-test-policy-tmp-path-removal-26` (commit `818a5c1c3292c06108df80dfe828453b19b687e2`, pull request #27)
- **Merge base:** `11f97486dbd86608b293208d17339d391cc376fb`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (head SHA `818a5c1`, range `11f9748..818a5c1`) and `git diff origin/main...HEAD`
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0026-unit-test-policy-tmp-path-removal/evidence/**`
  - Additional evidence: reviewer commands `gh pr checks 27`, `gh pr view 27 --json headRefOid,baseRefName,state`, `gh run view 46922932208 --log`, the AC grep and diff commands re-run on the head, logical line counts with `@(Get-Content -LiteralPath <path>).Count`, the manifest intersection, and `artifacts/python/coverage.json`
- **Feature folder used:** `.dev/active/0026-unit-test-policy-tmp-path-removal`
- **Requirements source:** `spec.md` (AC-1 to AC-16) and `user-story.md` (US-1 to US-7)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature` explicitly.
- **Scope note:** `evidence/qa-gates/ci-run.2026-12-02T16-11.md` is present in the working tree but not committed at the reviewed head; the reviewer confirmed the CI facts independently through `gh`. Spec AC-1, AC-2, AC-11, AC-12, and AC-14 name `evidence/qa/` and `evidence/coverage/`; the plan replaced these non-canonical paths with `evidence/qa-gates/` (`EVIDENCE_LOCATION_OVERRIDE_REJECTED` recorded in the plan), and the evidence there is accepted.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0026-unit-test-policy-tmp-path-removal/spec.md` — primary source (AC-1 to AC-16)
- `.dev/active/0026-unit-test-policy-tmp-path-removal/user-story.md` — secondary source (US-1 to US-7, each mapped to spec AC numbers)

### From spec.md

1. AC-1: no `tmp_path`, `tmpdir`, or `tempfile` in the six in-scope test files.
2. AC-2: no reworked or added test creates, opens, reads, writes, or deletes a real file or directory; each grep hit classified.
3. AC-3: per-file collected test count not lower than the Phase 0 count.
4. AC-4: each reworked test keeps equivalent assertions, none removed or weakened (named special cases).
5. AC-5: the three `run_probe` input combinations with the named assertions.
6. AC-6: QIF capturing fake builds `io.StringIO(newline=<received newline>)`, records `encoding` and `ensure_parent`, captures in `close()`; CSV CRLF and LF assertions unchanged and passing.
7. AC-7: public signatures unchanged; `parse_qfx` routes both reads through `open_for_read` with explicit `binary`, text read outside the `try`; callers unmodified.
8. AC-8: under `quicken_helper/`, only `qfx_to_txns.py` and `qdx_probe.py` change; `qif_loader.py`, `qif_writer.py`, `pyproject.toml`, `poetry.lock` unchanged.
9. AC-9: unit tests for each new helper (valid, empty, error) and for the `parse_qfx` seam (empty, malformed, `FileNotFoundError`); Google-style docstrings.
10. AC-10: Black, Ruff, Pyright strict clean; no added `# noqa` or `# type: ignore`.
11. AC-11: launcher pytest suite passes in the final QA loop.
12. AC-12: totals at or above 64%/44%, not below Phase 0; no per-file figure under `quicken_helper/` below Phase 0.
13. AC-13: `tests/gui_viewers/test_merge_tab.py` unchanged.
14. AC-14: no `.push-down-manifest.json` key path changed.
15. AC-15: every touched production and test file at or below 800 logical lines.
16. AC-16: CI on the pull-request head green on the five named checks (CI-dependent).

### From user-story.md

17. US-1 (AC-1, AC-2)
18. US-2 (AC-3, AC-4, AC-5, AC-6)
19. US-3 (AC-7, AC-8)
20. US-4 (AC-9)
21. US-5 (AC-10, AC-11, AC-12)
22. US-6 (AC-13, AC-14, AC-15)
23. US-7 (AC-16)

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC-1 no temp-file tokens | PASS | `git grep` exits 1 with no output at HEAD | `git grep -nE "tmp_path\|tmpdir\|tempfile" HEAD -- <six files>` | Already checked; reviewer re-ran |
| 2 | AC-2 no real file access | PASS | Hit classification in `evidence/qa-gates/scope-and-ac-check.2026-12-02T16-01.md`; guard plugin flagged all 17 reworked tests at baseline (`fs-guard-fail-before.2026-12-02T15-43.md`) and none at final QC; reviewer inspection: every `open`/`write_*`/`mkdir` in reworked tests targets a stub path or a recorder installed through `monkeypatch`; output paths are relative and never created | `git grep -nE "open\(\|write_text\|read_text\|write_bytes\|read_bytes\|mkdir\|touch\(\|unlink" -- <six files>`; diff inspection | Already checked |
| 3 | AC-3 collected counts | PASS | 7/7, 12/20, 5/9, 6/6, 8/8, 7/7 (Phase 0 / final) | launcher `pytest --collect-only -q <six files>` (`test-collection.2026-12-02T16-00.md`) | Already checked |
| 4 | AC-4 equivalent assertions | PASS | Reviewer compared each reworked test with `origin/main`: all original assertions kept or tightened (`lines_read > 0` -> `== 3`; existence -> recorder content checks; `Café` test asserts encoding `"utf-8"` and `PCafé\n` after round-trip; empty-input test asserts one opener call and `""`). Matches plan `### Assertion Mapping (AC-4)` | `git diff origin/main...HEAD -- tests/` | Already checked |
| 5 | AC-5 `run_probe` combinations | PASS | `out=None` with QIF stub (`exists()` True); `.txt` with QIF stub asserting `ensure_dir` got `out.parent`, every artifact written through `write_bytes`, `00000004`, report text equals returned report; directory with `qif=None` asserting `ensure_dir` got the directory and non-empty `qdx_probe_report.txt` text. `qdx_probe.py` covered branches 50/80 equal Phase 0 | Inspection of `tests/legacy/test_qdx_probe.py`; `coverage-comparison.2026-12-02T16-00.md` | Already checked |
| 6 | AC-6 newline and CRLF | PASS | `_capture_qif` in both writer files returns `CapturingStringIO(newline=newline)`, records `encoding` and `ensure_parent`, captures in `close()`; CSV helpers and CRLF/LF tests have no diff; both files pass in the final gate and CI | Inspection; launcher run in `final-qc-pytest.2026-12-02T16-00.md` | Already checked |
| 7 | AC-7 signatures and seam | PASS | No `def` line of an existing function changed; `parse_qfx` text read at line 54 outside the `try`, binary read at line 64 inside it; no caller module in the diff; Pyright 0 errors | `git diff origin/main...HEAD -- quicken_helper/` | Already checked |
| 8 | AC-8 production scope | PASS | Output lists only `quicken_helper/legacy/qdx_probe.py` and `quicken_helper/legacy/qfx_to_txns.py` | `git diff --name-only origin/main...HEAD -- quicken_helper/ pyproject.toml poetry.lock` | Already checked; reviewer re-ran |
| 9 | AC-9 seam unit tests and docstrings | PASS | 8 helper tests (`ensure_dir` valid/error, `write_bytes` valid/empty/error, `write_text` valid/empty/error) and 4 `parse_qfx` tests (empty, unterminated, non-numeric `TRNAMT` -> `"0.00"`, `FileNotFoundError`) with failing fake `ofxparse` via `monkeypatch.setitem`; each helper has `Args:`, `Returns:`, `Raises:` | Inspection; final gate | Already checked; `"0.00"` is the `_tx` string form of `0.0` (plan note) |
| 10 | AC-10 toolchain and suppressions | PASS | `final-qc-python-static.2026-12-02T15-59.md` exit 0 for all three; CI static job pass; suppression filter exits 1 | `git diff origin/main...HEAD -U0 -- quicken_helper tests \| grep -E "^\+.*(# noqa\|# type: ignore)"` | Already checked; reviewer re-ran the filter |
| 11 | AC-11 launcher suite passes | PASS | 429 passed, 0 failed (`final-qc-pytest.2026-12-02T16-00.md`); CI `429 passed in 11.70s` | launcher `pytest --cov=quicken_helper --cov-branch --cov-report=term-missing` | Already checked |
| 12 | AC-12 coverage | PASS | Totals 64.43% line / 44.21% branch (Phase 0 64.29% / 44.13%); `compare result: 0 FAIL`; reviewer confirmed totals and the two changed files from `artifacts/python/coverage.json` | `coverage-comparison.2026-12-02T16-00.md`; CI step `Enforce Python coverage thresholds` | Already checked |
| 13 | AC-13 `test_merge_tab.py` unchanged | PASS | No output | `git diff --name-only origin/main...HEAD -- tests/gui_viewers/test_merge_tab.py` | Already checked; reviewer re-ran |
| 14 | AC-14 no push-down path changed | PASS | 706 manifest keys, 47 changed paths, empty intersection (reviewer); `validate_push_down_integration` verdict pass (orchestrator) | Python intersection of `.push-down-manifest.json` keys with `git diff --name-only origin/main...HEAD` | Already checked |
| 15 | AC-15 file size | PASS | 371, 146, 244, 368, 323, 412, 443, 299 logical lines | `@(Get-Content -LiteralPath <path>).Count` per file | Already checked; reviewer re-ran |
| 16 | AC-16 CI green on PR head | PASS | `gh pr checks 27`: `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate` all `pass`; `gh pr view 27` head `818a5c1c3292c06108df80dfe828453b19b687e2` equals the reviewed head; run 46922932208 log shows `429 passed` and both threshold lines | `gh pr checks 27`; `gh pr view 27 --json headRefOid`; `gh run view 46922932208 --log` | Checked off by this review; the S9 gate re-verifies the final head after the evidence and check-off commit |
| 17 | US-1 (AC-1, AC-2) | PASS | as AC-1 and AC-2 | — | Already checked |
| 18 | US-2 (AC-3 to AC-6) | PASS | as AC-3 to AC-6 | — | Already checked |
| 19 | US-3 (AC-7, AC-8) | PASS | as AC-7 and AC-8 | — | Already checked |
| 20 | US-4 (AC-9) | PASS | as AC-9 | — | Already checked |
| 21 | US-5 (AC-10 to AC-12) | PASS | as AC-10 to AC-12 | — | Already checked |
| 22 | US-6 (AC-13 to AC-15) | PASS | as AC-13 to AC-15 | — | Already checked |
| 23 | US-7 (AC-16) | PASS | as AC-16 | — | Checked off by this review |

---

## Summary

**Overall Feature Readiness:** PASS

**Criteria summary:**
- **PASS:** 23 criteria (16 spec, 7 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None.

**Recommended follow-up verification steps:**

1. Commit `evidence/qa-gates/ci-run.2026-12-02T16-11.md`, the review artifacts, and the AC-16 and US-7 check-offs; then let the S9 CI green gate confirm `ci_gate.conclusion == "success"` with `ci_gate.head_sha` equal to the final PR head.
2. When `tests/gui_viewers/test_merge_tab.py` is reworked after the Tk replacement, apply the same boundary-fake pattern and bring the file to 800 logical lines or fewer.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** were checked off in the authoritative source files where not already checked (checkbox change only, criterion text unchanged).
- No criterion is PARTIAL, FAIL, or UNVERIFIED.

Newly checked off by this review:
- `spec.md`: AC-16.
- `user-story.md`: US-7.

### AC Status Summary

- Source: `.dev/active/0026-unit-test-policy-tmp-path-removal/spec.md`, `.dev/active/0026-unit-test-policy-tmp-path-removal/user-story.md`
- Total AC items: 23
- Checked off (delivered): 23
- Remaining (unchecked): 0
- Items remaining: None.

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0026-unit-test-policy-tmp-path-removal/spec.md` | 16 | 16 | 0 | Checkbox-backed |
| `.dev/active/0026-unit-test-policy-tmp-path-removal/user-story.md` | 7 | 7 | 0 | Checkbox-backed |

The `## Definition of Done` and `## Seeded Test Conditions (from potential)` checklists in `spec.md` are not acceptance criteria and were not changed.
