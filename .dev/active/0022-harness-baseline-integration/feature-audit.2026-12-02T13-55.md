# Feature Audit: harness-baseline-integration (#22)

---

**Audit Date:** 2026-12-02
**Feature Folder:** `.dev/active/0022-harness-baseline-integration`
**Base Branch:** `main`
**Head Branch:** `feature/harness-baseline-integration-22`
**Work Mode:** `full-feature`
**Audit Type:** Re-review acceptance audit (concurrent mode); earlier audit `feature-audit.2026-12-02T13-41.md` at head `a25b5307f871121660917c273fede2383ec1a688`

---

## Scope and Baseline

- **Base branch:** `main` (`origin/main` at commit `6185eaef8089655a6176225b5fadd6885dd9f9c4`)
- **Head branch/commit:** `feature/harness-baseline-integration-22` (commit `ea25f841d31a4633cb3d2a1f94752472e77f07b4`)
- **Merge base:** `6185eaef8089655a6176225b5fadd6885dd9f9c4`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (refreshed at the reviewed head; `Head SHA: ea25f841d31a4633cb3d2a1f94752472e77f07b4`, `CI status (HEAD)`: completed)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0022-harness-baseline-integration/evidence/**`, including `evidence/qa-gates/ci-run.2026-12-02T13-48.md` and `evidence/qa-gates/push-down-validation.2026-12-02T13-48.md`
  - Additional evidence: reviewer check-only commands `git diff a25b530..ea25f84`, `gh run view 46894957101`, `gh pr checks 23`, `gh pr view 23`
- **Feature folder used:** `.dev/active/0022-harness-baseline-integration`
- **Requirements source:** `spec.md` and `user-story.md` (both carry the same AC-01 to AC-26 checkbox list)
- **Work mode resolution note:** `issue.md` line 10 states `- Work Mode: full-feature` explicitly.
- **Scope note:** The audit covers the full branch diff `6185eae..ea25f84`. The delta since the earlier audit (`af025ab`, `ea25f84`) changes `pyproject.toml` (Pyright platform), `.github/workflows/ci.yml` (quality job runner), `CLAUDE.md` (one line under `## Trunk and CI`), and adds one `.dev/potential/` entry plus the earlier review files. Each criterion affected by those files was re-evaluated; criteria on unchanged files carry their earlier verification, re-confirmed against the delta.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0022-harness-baseline-integration/spec.md` — primary source
- `.dev/active/0022-harness-baseline-integration/user-story.md` — secondary source (identical AC list)

### Acceptance criteria

1. AC-01: A root `CLAUDE.md` exists and its first line is exactly `@AGENTS.md`.
2. AC-02: `CLAUDE.md` contains a `## Coverage Thresholds` section with parseable `Line coverage >= NN%` and `Branch coverage >= NN%` lines, no earlier comparator-form statement, and `Get-FeatureReviewCoverageThreshold` returns those figures.
3. AC-03: The thresholds satisfy the Q9 decision rule against the `Phase 0 baseline` evidence.
4. AC-04: `CLAUDE.md` contains the `## Compliance Reading Order` section with the required files in order.
5. AC-05: `CLAUDE.md` contains `## Architecture`, `## Toolchain` (launcher command), `## Trunk and CI` (trunk `main` and the four names), and `## Repository Hygiene`.
6. AC-06: `.github/workflows/ci.yml` has the required name, triggers, job names, Python and Poetry versions, toolchain steps, coverage reports, threshold step, `CI full run`, `CI Required Gate`, and no `codecov` or `secrets.` reference.
7. AC-07: `.github/workflows/devcontainer-ci.yml` triggers only on `workflow_dispatch` and on `pull_request` restricted to `.devcontainer/**`.
8. AC-08: [CI-dependent] Workflow `CI` concludes `success` for event `pull_request` on the PR head; the three named checks are in bucket `pass`; no check is in bucket `fail`, `cancel`, or `pending`.
9. AC-09: [CI-dependent] In that run, the step `Enforce Python coverage thresholds` concludes `success`.
10. AC-10: `pytest-xdist` declared and locked; `poetry check --lock` exits 0.
11. AC-11: `pytest.ini` absent; `[tool.pytest.ini_options]` and `[tool.coverage.run]` as specified; no `omit`/`exclude` under `quicken_helper/`.
12. AC-12: The launcher `pytest` suite exits 0.
13. AC-13: The launcher coverage run exits 0, writes both reports, records baseline and final figures, and meets the `CLAUDE.md` thresholds.
14. AC-14: Black, Ruff, and Pyright exit 0; Pyright reports 0 errors.
15. AC-15: Lint scope exclusions in `pyproject.toml` as specified; no `diagnosticMode` key.
16. AC-16: No covered file in the branch diff exceeds 800 logical lines; merge-tab files untouched; `config/file-size-baseline.json` absent.
17. AC-17: `.github/drm-copilot/ci-required-checks.json` does not exist.
18. AC-18: Legacy documents archived under `docs/archive/` with `.archive.md` names.
19. AC-19: `docs/README.md` and `docs/developer-tooling.md` updated as specified.
20. AC-20: Every relative link target in the scoped Markdown files resolves.
21. AC-21: `.dev/potential/` contains the required entries.
22. AC-22: `.gitignore` and tracked-file hygiene as specified.
23. AC-23: `git diff --name-only <base>...HEAD -- quicken_helper tests` prints nothing.
24. AC-24: Push-down integrity after commit `9550ea3`; TypeScript pack files present; push-down record tracked.
25. AC-25: The `validate_push_down_integration` verdict is `pass` on the final branch head.
26. AC-26: The pull request targets base `main`, and `origin/master` and `origin/refactor/typed-data-model` at merge time equal the commits recorded in the Phase 0 evidence.

The `user-story.md` list is identical in numbering and text (26 checkbox items). The inventory above abbreviates the criterion text; the source files hold the full text.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC-01 root `CLAUDE.md` imports `AGENTS.md` | PASS | `CLAUDE.md` line 1 is `@AGENTS.md` | Read `CLAUDE.md` | Delta adds only line 65. |
| 2 | AC-02 parseable threshold lines | PASS | `CLAUDE.md` lines 11-12 unchanged by the delta; hook returned Line=64, Branch=44 | `evidence/qa-gates/claude-md-threshold-check.2026-12-02T13-21.md`; `git diff a25b530..ea25f84 -- CLAUDE.md` | The added line 65 has no comparator-form coverage statement. |
| 3 | AC-03 Q9 decision rule | PASS | Baseline 64.29% / 44.13% -> interim 64 / 44 | `evidence/other/coverage-threshold-decision.2026-12-02T13-20.md` | Unchanged. |
| 4 | AC-04 compliance reading order | PASS | `CLAUDE.md` lines 16-28 | Read `CLAUDE.md` | Unchanged. |
| 5 | AC-05 required sections and names | PASS | Sections present; `## Trunk and CI` still names `main` and the four names; line 65 added | Read `CLAUDE.md` | |
| 6 | AC-06 CI workflow shape | PASS | Name, triggers, job names, Python 3.13, Poetry 2.5.1, toolchain steps, report paths, threshold step 64/44, `CI full run`, `CI Required Gate` unchanged; delta changes only `runs-on` and `defaults.run.shell` (lines 21-26), which AC-06 does not constrain; no `codecov`, no `secrets.` | Read `.github/workflows/ci.yml`; `git diff a25b530..ea25f84 -- .github/workflows/ci.yml` | |
| 7 | AC-07 Dev Container triggers | PASS | `devcontainer-ci.yml` unchanged by the delta | `git diff --stat a25b530..ea25f84` | |
| 8 | AC-08 CI green on PR head | PASS | Run 46894957101: workflow `CI`, event `pull_request`, conclusion `success`, head `ea25f841d31a4633cb3d2a1f94752472e77f07b4`; `gh pr checks 23` lists exactly `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`, all `pass`; no other check on the head | `gh run view 46894957101 --json jobs,event,conclusion,headSha`; `gh pr checks 23`; `evidence/qa-gates/ci-run.2026-12-02T13-48.md` | Newly checked off. |
| 9 | AC-09 threshold step concludes success | PASS | Step `Enforce Python coverage thresholds` conclusion `success`; log prints `Line coverage 64.29% (threshold 64%)` and `Branch coverage 44.13% (threshold 44%)` | `gh run view 46894957101 --log`; `evidence/qa-gates/ci-run.2026-12-02T13-48.md` | Newly checked off. |
| 10 | AC-10 `pytest-xdist` declared and locked | PASS | Dev dependency and lock entry; CI `Install dependencies` success | `evidence/other/poetry-check-lock.2026-12-02T13-16.md` | `poetry.lock` unchanged by the delta. |
| 11 | AC-11 pytest/coverage configuration | PASS | Delta adds only `pythonPlatform` under `[tool.pyright]`; pytest and coverage sections unchanged | `git diff a25b530..ea25f84 -- pyproject.toml` | |
| 12 | AC-12 launcher exits 0 | PASS | Exit 0, 417 passed | `evidence/qa-gates/final-launcher-plain.2026-12-02T13-32.md` | No `.py` change in the delta. |
| 13 | AC-13 coverage run, figures recorded, thresholds met | PASS | Baseline and final 64.29% / 44.13%; CI confirms the same figures | `evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`; `evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md` | |
| 14 | AC-14 static toolchain clean | PASS | Local final QC clean; CI at the reviewed head: `121 files would be left unchanged`, `All checks passed!`, `0 errors, 0 warnings, 0 informations` | `evidence/qa-gates/final-qc-python-static.2026-12-02T13-30.md`; `gh run view 46894957101 --log` | `pythonPlatform = "Windows"` equals the platform of the local runs. |
| 15 | AC-15 lint scope | PASS | Exclusions unchanged; no `diagnosticMode` | Read `pyproject.toml` | The added `pythonPlatform` key is outside AC-15's constraints. |
| 16 | AC-16 file size | PASS | No covered-extension file added or modified in `6185eae..ea25f84`; merge-tab files untouched; `config/file-size-baseline.json` absent | `git diff --name-only --diff-filter=AM 6185eae..ea25f84` filtered by extension (no match) | |
| 17 | AC-17 no CI data file | PASS | File absent | `git diff --stat a25b530..ea25f84` | Unchanged. |
| 18 | AC-18 legacy documents archived | PASS | Twelve R100 renames | Earlier verification; no `docs/` path in the delta | |
| 19 | AC-19 docs updated | PASS | No `docs/` path in the delta | Earlier verification | |
| 20 | AC-20 relative links resolve | PASS | 11 targets, 0 unresolved; the delta adds no relative link in a scoped file (`CLAUDE.md` line 65 has none) | `evidence/qa-gates/link-check.2026-12-02T13-30.md`; delta inspection | |
| 21 | AC-21 potential entries | PASS | The seven required entries remain; an eighth entry (`2026-12-02-convert-tab-empty-input-path-guard.md`) is additional | `ls .dev/potential/` | |
| 22 | AC-22 repository hygiene | PASS | No `.gitignore` or `artifacts/` path in the delta | `git diff --stat a25b530..ea25f84` | |
| 23 | AC-23 no product or test change | PASS | No path under `quicken_helper/` or `tests/` in `6185eae..ea25f84`; the Linux test failure was addressed by configuration and a recorded follow-up, not by a code or test edit | `git diff --name-only 6185eae..ea25f84 -- quicken_helper tests` (empty) | |
| 24 | AC-24 push-down integrity | PASS | Delta touches no manifest key and not `.push-down-manifest.json` | `git diff --stat a25b530..ea25f84` | |
| 25 | AC-25 push-down integration verdict | PASS | `validate_push_down_integration` verdict `pass` at head `ea25f841d31a4633cb3d2a1f94752472e77f07b4` (V1 pass, V5 pass, others not applicable) | `evidence/qa-gates/push-down-validation.2026-12-02T13-48.md` | Newly checked off. The evidence file is not yet committed; it must be committed with the review artifacts. |
| 26 | AC-26 PR base and branch refs at merge | UNVERIFIED | PR base is `main` (`gh pr view 23`); branch-ref comparison is a merge-time check | `evidence/baseline/branch-refs.2026-12-02T13-16.md` | Owned by the orchestrator at merge. |

---

## Summary

**Overall Feature Readiness:** READY (AC-26 is a merge-time check owned by the orchestrator)

**Criteria summary:**
- **PASS:** 25 criteria
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 1 criterion (AC-26, merge-time by design)
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. AC-26: merge-time comparison of `origin/master` and `origin/refactor/typed-data-model` with the Phase 0 evidence; outstanding by design.

**Recommended follow-up verification steps:**

1. Commit `evidence/qa-gates/ci-run.2026-12-02T13-48.md` and `evidence/qa-gates/push-down-validation.2026-12-02T13-48.md` with the review artifacts and the AC check-offs, then re-run the S9 CI green gate on the new head.
2. At merge, compare `origin/master` and `origin/refactor/typed-data-model` with `evidence/baseline/branch-refs.2026-12-02T13-16.md` for AC-26.
3. Optional: record the Windows runner and Pyright platform decision as a deviation under `evidence/other/` (code review Minor finding).

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** may be checked off in the authoritative source file(s) if they are represented as markdown checkboxes and are not already checked.
- Criteria evaluated as **PARTIAL**, **FAIL**, or **UNVERIFIED** must remain unchecked.

### Acceptance Criteria Status

- Source: `.dev/active/0022-harness-baseline-integration/spec.md`, `.dev/active/0022-harness-baseline-integration/user-story.md`
- Total AC items: 26 per file
- Checked off (delivered): 25 per file
- Remaining (unchecked): 1 per file
- Items remaining: AC-26 (PR base and branch refs at merge)

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0022-harness-baseline-integration/spec.md` | 26 | 25 | 1 | Checkbox-backed |
| `.dev/active/0022-harness-baseline-integration/user-story.md` | 26 | 25 | 1 | Checkbox-backed |

Newly checked off in this review, in both source files: AC-08, AC-09, and AC-25. Only the checkbox marker was changed; criterion text is unchanged. AC-26 remains unchecked.
