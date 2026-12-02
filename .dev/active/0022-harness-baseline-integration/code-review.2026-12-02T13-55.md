# Code Review: harness-baseline-integration (#22)

---

**Review Date:** 2026-12-02
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0022-harness-baseline-integration`
**Feature Folder Selection Rule:** Only active feature folder changed on the branch; its number matches issue 22 in the branch name.
**Base Branch:** `main` (`origin/main` at `6185eaef8089655a6176225b5fadd6885dd9f9c4`, the merge base)
**Head Branch:** `feature/harness-baseline-integration-22` at `ea25f841d31a4633cb3d2a1f94752472e77f07b4`
**Review Type:** Re-review (concurrent mode); earlier review `code-review.2026-12-02T13-41.md` at head `a25b5307f871121660917c273fede2383ec1a688`

---

## Executive Summary

The full branch diff `6185eae..ea25f84` was reviewed. The part unchanged since the earlier review (configuration, workflow, documentation, hygiene, and the owner's TypeScript pack push-down) was re-confirmed; the earlier conclusions hold. The delta `a25b530..ea25f84` consists of two CI fixes and the earlier review files:

- `af025ab`: `pyproject.toml` lines 99-101 add `pythonPlatform = "Windows"` under `[tool.pyright]`.
- `ea25f84`: `.github/workflows/ci.yml` lines 21-26 move the quality job to `windows-latest` with `defaults.run.shell: bash`; `CLAUDE.md` line 65 documents both decisions; `.dev/potential/2026-12-02-convert-tab-empty-input-path-guard.md` records the production defect behind the Linux test failure.

Workflow `CI` run 46894957101 concluded `success` for event `pull_request` on the reviewed head, with `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate` in bucket `pass` and the step `Enforce Python coverage thresholds` reporting 64.29% line and 44.13% branch against 64% and 44%. The reviewer confirmed this with `gh run view` and `gh pr checks`.

**What changed (delta):**
- Quality job runner: `ubuntu-latest` -> `windows-latest`, with all `run:` steps under Git Bash. Job and step names are unchanged.
- Pyright analysis platform pinned to Windows.
- One `.dev/potential/` entry added; one `CLAUDE.md` line added.

**Assessment of the delta:**
- Windows runner: acceptable. Neither the spec (Behavior item 3, AC-06) nor `.claude/rules/ci-workflows.md` fixes the runner operating system; the rule governs `pwsh` steps only and no step uses `pwsh`. The application targets Windows (Tk desktop interface, `winreg`, `windll`), so CI now exercises the supported platform. The `.venv` cache key includes `runner.os` (line 49), so no cross-platform cache reuse occurs. The `mkdir -p` steps and the `<<'PY'` heredoc run under Git Bash; the green run confirms this.
- Pyright pin: acceptable. Strict mode is retained and no diagnostic rule is relaxed. Local Windows runs already analyzed as Windows, so the `Phase 0 baseline` comparison is unaffected; Linux hosts (dev container) now match. Pyright now treats the `sys.platform == "darwin"` branch of `quicken_helper/gui_viewers/scaling.py` (line 66) as unreachable; that branch was equally unanalyzed on Windows hosts before the branch.
- `ConvertTab` guard defect: correctly handled as a recorded follow-up. AC-23 forbids production and test changes, the defect pre-exists the branch, and the potential entry states the cause, the reproduction (run 46894578871), the proposed behavior, and acceptance criteria that include a Linux run. The failing test was not skipped or marked.

**Top 3 risks:**
1. Linux execution of the suite is no longer exercised by CI, so platform-dependent defects such as the `ConvertTab` guard can recur unnoticed; the potential entry includes a Linux run as a test condition.
2. The coverage thresholds are stated in two places (`CLAUDE.md` lines 11-12 and `ci.yml` lines 79-80) and are kept equal by hand.
3. Spec Constraints & Risks line 127 still describes Linux CI; the runner decision is recorded in `CLAUDE.md` and CI evidence but not in the spec or a deviation record.

**PR readiness recommendation:** **Go** — no Blocking finding; AC-26 remains a merge-time orchestrator check.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `.dev/active/0022-harness-baseline-integration/spec.md` | line 127 (Constraints & Risks) | The spec still states that the suite runs on Linux in CI. The quality job now runs on `windows-latest`; the decision is documented in `CLAUDE.md` line 65 and `evidence/qa-gates/ci-run.2026-12-02T13-48.md` but not as a spec note or a deviation record under `evidence/other/`. | Add a dated deviation record under `evidence/other/` (or a spec revision note) stating the runner change, the Pyright pin, and the two failing runs. | Keeps the requirement record consistent with the delivered workflow for later readers. | `git diff a25b530..ea25f84 -- .github/workflows/ci.yml`; `spec.md` line 127 |
| Minor | `.github/workflows/ci.yml` | lines 79-80 | Thresholds `LINE_THRESHOLD: "64"` and `BRANCH_THRESHOLD: "44"` duplicate `CLAUDE.md` lines 11-12 (carried from the earlier review). | Update both together when thresholds are raised, or derive the CI figures from `CLAUDE.md` in that follow-up. | A one-sided edit would make the CI gate and the review gate disagree. | `CLAUDE.md` lines 11-12; `ci.yml` lines 79-80 |
| Info | `.dev/potential/2026-12-02-convert-tab-empty-input-path-guard.md` | whole file | Pre-existing defect: `Path("")` is truthy and exists, so the empty-input guard in `ConvertTab.run_conversion` never fires; `test_run_missing_input_shows_error` passes on Windows only through the broad exception handler. Correctly deferred under AC-23. | Promote the entry to an issue; include a Linux run in its verification. | The test currently does not verify the guard it names. | CI run 46894578871 (failed at `af025ab`); potential entry lines 9-11 |
| Info | `pyproject.toml` | lines 99-101 | `pythonPlatform = "Windows"` makes Pyright skip non-Windows platform branches (for example `scaling.py` line 66, `sys.platform == "darwin"`). | None for this branch; revisit if macOS or Linux support is added. | Consistent with the Windows target; no change in analysis on Windows hosts. | `scaling.py` lines 24, 66 |
| Info | `CLAUDE.md` | lines 11-14 | Interim thresholds 64% line and 44% branch, derived from the measured `Phase 0 baseline` (64.29% / 44.13%), govern under threshold precedence. | Follow `.dev/potential/2026-12-02-coverage-threshold-increase.md`. | Documented, measured, tracked; no exclusion used. | `evidence/other/coverage-threshold-decision.2026-12-02T13-20.md` |
| Info | `.github/workflows/ci.yml` | lines 66-67 | Step `Create runtime log directory` works around import-time logging configuration. | None for this branch; tracked in `.dev/potential/2026-12-02-import-time-logging-configuration.md`. | Recorded deviation; production code out of scope. | `evidence/other/deviation-logs-directory.2026-12-02T13-19.md` |
| Info | `.github/workflows/ci.yml` | lines 30, 33, 46, 102 | Third-party actions pinned to major tags (`@v4`, `@v5`), not commit SHAs. | Consider SHA pinning in the later CI restructuring feature. | `permissions: contents: read` limits impact. | `ci.yml` |
| Nit | `pyproject.toml` | line 100 | Comment says "including Linux CI"; the quality job no longer runs on Linux. | Reword to "including Linux hosts such as the dev container" when the file is next edited. | Comment accuracy only. | `pyproject.toml` lines 99-100; `ci.yml` line 23 |

No Blocker and no Major findings. The earlier Blocker `modified-workflow-needs-green-run` is cleared by CI run 46894957101 on the reviewed head. No covered file (extensions `.py .ps1 .psm1 .ts .tsx .js .cjs .mjs .cs .sh .bats`) was added or modified, so there is no file-size Warning row.

---

## Implementation Audit

### Python implementation audit (configuration only)

#### What changed well

- The two CI failures were resolved without editing production or test code, without suppressions, and without skip markers, which keeps AC-23 and the no-skip policy intact.
- The runner change is localized to the quality job; `CI full run` and `CI Required Gate` stay on `ubuntu-latest`, which is sufficient for their shell-only steps.
- `[tool.coverage.run]` keeps every production file in the denominator; the delta does not touch coverage configuration.

#### Typing and API notes

- `typeCheckingMode = "strict"` retained; `pythonPlatform` affects platform narrowing only. No public API change.

#### Error handling and logging

- The inline threshold script (`ci.yml` lines 81-98) guards zero denominators and prints both figures; under Git Bash on Windows it ran and printed the expected values.
- `CI Required Gate` (`ci.yml` lines 119-136) fails unless both needed jobs report `success`.

---

## Test Quality Audit

No test module changed. The suite passes locally and in CI with identical coverage totals.

### Reviewed test and QA artifacts

- `evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md` — `Phase 0 baseline`, 417 passed, 64.29% / 44.13%.
- `evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md` — final local run, 417 passed, 64.29% / 44.13%.
- `evidence/qa-gates/final-qc-python-static.2026-12-02T13-30.md` — Black, Ruff, Pyright clean.
- `evidence/qa-gates/ci-run.2026-12-02T13-48.md` — CI run 46894957101 at the reviewed head; re-confirmed by the reviewer with `gh`.
- `evidence/qa-gates/push-down-validation.2026-12-02T13-48.md` — `validate_push_down_integration` verdict `pass` at the reviewed head.

### Quality assessment prompts

- **Determinism:** Identical totals across baseline, final QC, and CI.
- **Isolation:** Unchanged; no test edits.
- **Speed:** 13.29 s in CI for 417 tests with coverage.
- **Diagnostics:** `test_run_missing_input_shows_error` passes for an incidental reason on Windows (Info finding); recorded for follow-up.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | PASS | `ci.yml` contains no `secrets.` reference and no Codecov step. |
| No unsafe subprocess or command construction | PASS | `run:` blocks use fixed commands; `${{ }}` expressions feed `env:` only (`ci.yml` lines 126-128). |
| Input validation at boundaries | PASS | Threshold script handles zero denominators. |
| Error handling remains explicit | PASS | No `pwsh` steps; `bash` steps fail on non-zero exit. |
| Configuration / path handling is safe | PASS | `permissions: contents: read`; cache key separated by `runner.os`. |
| Push-down integrity | PASS | Delta touches no `.push-down-manifest.json` key; `validate_push_down_integration` verdict `pass` at the reviewed head. |

---

## Research Log

No external research was required. The review relied on the repository research record, the PR-context bundle refreshed at the reviewed head, direct inspection of the delta, and the CI run metadata and log retrieved with `gh`.

---

## Verdict

The change is correct and complete against every acceptance criterion that can be verified before merge. Moving the quality job to a Windows runner and pinning the Pyright platform are consistent with the spec, which does not fix the runner, and with the repository rules. The `ConvertTab` defect is handled correctly as a recorded follow-up under the AC-23 non-goal. No Blocking finding remains; the two Minor findings are documentation consistency items.

Recommendation: Go. AC-26 is verified by the orchestrator at merge.
