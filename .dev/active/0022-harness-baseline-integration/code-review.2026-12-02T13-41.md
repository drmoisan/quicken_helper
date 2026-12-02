# Code Review: harness-baseline-integration (#22)

---

**Review Date:** 2026-12-02
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0022-harness-baseline-integration`
**Feature Folder Selection Rule:** Only active feature folder changed on the branch; its number matches issue 22 in the branch name.
**Base Branch:** `main` (`origin/main` at `6185eaef8089655a6176225b5fadd6885dd9f9c4`, the merge base)
**Head Branch:** `feature/harness-baseline-integration-22` at `a25b5307f871121660917c273fede2383ec1a688`
**Review Type:** Initial review (concurrent mode; CI on the PR head not yet available)

---

## Executive Summary

The branch adapts the repository to the harness 2.0.2 gates through configuration, workflow, documentation, and repository-hygiene changes, plus the owner's TypeScript pack push-down (commit `9550ea3`). No production or test Python module changes. The evidence reviewed comprises the PR-context summary and appendix at the reviewed head, the feature evidence under `evidence/`, and direct inspection of every non-evidence changed file. The implementation matches the spec closely, and the local toolchain and launcher runs are clean.

**What changed:**
- `CLAUDE.md` (added): `@AGENTS.md` import, interim thresholds (line 64%, branch 44%) in the parseable one-metric-per-line form, reading order, architecture, toolchain, trunk and CI, hygiene.
- `.github/workflows/ci.yml` (rewritten): workflow `CI` with jobs `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`; Python 3.13, Poetry 2.5.1, Black/Ruff/Pyright, `pytest -n auto` with coverage, inline threshold enforcement, coverage upload.
- `.github/workflows/devcontainer-ci.yml`: triggers limited to `workflow_dispatch` and `pull_request` on `.devcontainer/**`.
- `pyproject.toml` / `poetry.lock` / `pytest.ini`: `pytest-xdist` added; pytest options moved into `[tool.pytest.ini_options]`; `[tool.coverage.run]` added without omissions; lint scope excludes harness trees; `diagnosticMode` removed; `pytest.ini` deleted.
- `.gitignore`: eleven repository-owned lines after the managed block; six generated or state files untracked.
- Twelve documents moved to `docs/archive/` (R100 renames); `docs/README.md` and `docs/developer-tooling.md` updated; seven `.dev/potential/` entries added.

**Top 3 risks:**
1. The rewritten `CI` workflow has not yet run on GitHub-hosted Linux; first-run risks include tkinter availability, path case sensitivity, and xdist worker interaction (spec Constraints & Risks).
2. The coverage thresholds are stated in two places (`CLAUDE.md` lines 11-12 and `ci.yml` lines 74-75) and are kept equal by hand.
3. The `logs/` import-time precondition is worked around in CI and documentation rather than fixed; the defect is tracked in `.dev/potential/2026-12-02-import-time-logging-configuration.md`.

**PR readiness recommendation:** **Conditional Go** — ready to merge once workflow `CI` concludes `success` on the PR head; no code change is required.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Blocker | `.github/workflows/ci.yml` | lines 1-131 (also `.github/workflows/devcontainer-ci.yml` lines 3-6) | Rule `modified-workflow-needs-green-run`: workflow files are modified and no green run of workflow `CI` against the reviewed head is evidenced. Classified `awaiting_ci`. | Wait for the `CI` run on the PR head; the S9 CI green gate verifies `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate` in bucket `pass`. | A workflow change is proven only by a run on the runner (`.claude/rules/ci-workflows.md`, feature-review-workflow policy rule). | PR-context summary `CI status (HEAD)`: not available; `git diff --name-status 6185eae..HEAD` |
| Minor | `.github/workflows/ci.yml` | lines 73-75 | Thresholds `LINE_THRESHOLD: "64"` and `BRANCH_THRESHOLD: "44"` duplicate `CLAUDE.md` lines 11-12; the spec invariant that both state the same figures is maintained by hand. | When the thresholds are next raised (`.dev/potential/2026-12-02-coverage-threshold-increase.md`), update both locations together, or derive the CI figures from `CLAUDE.md` in that follow-up. | A one-sided edit would make the CI gate and the review gate disagree. | `CLAUDE.md` lines 11-12; `ci.yml` lines 74-75 |
| Minor | `.dev/active/0022-harness-baseline-integration/evidence/` | n/a | AC-25 (`validate_push_down_integration` verdict `pass` on the final head) has no feature evidence artifact; the result is reported by the orchestrator only. | Record the verdict and the head SHA in an evidence artifact (for example `evidence/qa-gates/push-down-integration.<timestamp>.md`) before AC-25 is checked off. | Acceptance check-off requires inspectable evidence. | `ls evidence/qa-gates/` shows no push-down validation artifact |
| Info | `CLAUDE.md` | lines 11-14 | Interim thresholds 64% line and 44% branch are below the harness defaults (85% / 75%); they derive from the measured `Phase 0 baseline` (64.29% / 44.13%) by the spec rule and govern under threshold precedence. | None for this branch; follow `.dev/potential/2026-12-02-coverage-threshold-increase.md`. | Documented, measured, and tracked; no exclusion used. | `evidence/other/coverage-threshold-decision.2026-12-02T13-20.md`; `evidence/qa-gates/claude-md-threshold-check.2026-12-02T13-21.md` (Line=64, Branch=44, source claude-md) |
| Info | `.github/workflows/ci.yml` | lines 61-62 | Step `Create runtime log directory` works around import-time logging configuration that opens `logs/app.log`. | None for this branch; the defect is tracked in `.dev/potential/2026-12-02-import-time-logging-configuration.md`. | Recorded deviation; production code is out of scope. | `evidence/other/deviation-logs-directory.2026-12-02T13-19.md` |
| Info | `pyproject.toml` | `[tool.pytest.ini_options] addopts` | `addopts` sets the lcov and json `--cov-report` targets; `ci.yml` lines 68-70 pass the same targets again plus `xml`. pytest-cov collapses duplicate report types, so the duplication is harmless. | No action required. | Clarifies that the CI flags are intentional and redundant with `addopts`. | `pyproject.toml` diff; `ci.yml` lines 64-70 |
| Info | `.github/workflows/ci.yml` | lines 25, 28, 41, 97 | Third-party actions are pinned to major tags (`@v4`, `@v5`) rather than commit SHAs. | Consider SHA pinning in the later CI restructuring feature. | Tag pinning is common practice; SHA pinning reduces supply-chain exposure. `permissions: contents: read` limits impact. | `ci.yml` |
| Nit | `.dev/active/0022-harness-baseline-integration/evidence/qa-gates/coverage-comparison.2026-12-02T13-32.md` | Output Summary, last bullet | Duplicated words: "they are and are tracked". | No change; evidence files are not altered after the fact. | Readability only. | File content |

No Major findings. The single Blocker is `awaiting_ci` and requires no code change.

---

## Implementation Audit

### Python implementation audit (configuration only)

#### What changed well

- `[tool.coverage.run]` uses `source = ["quicken_helper"]` with `branch = true` and no `omit`/`exclude`, so every production file stays in the denominator.
- Lint scope uses `extend-exclude` (Black, Ruff) and an extended Pyright `exclude`, which removes push-down-owned files from scope without editing them; `force-exclude = true` ensures Ruff honors exclusions when paths are passed explicitly (for example by pre-commit).
- Removing `pytest.ini` eliminates the configuration-precedence conflict with `[tool.pytest.ini_options]`.
- `-n` is not placed in `addopts`, so a plain `poetry run pytest` (VS Code Test Explorer) still runs serially.

#### Typing and API notes

- No new public Python API surface was added. `typeCheckingMode = "strict"` is retained; removing the Pylance-only `diagnosticMode` key has no effect on the CLI.

#### Error handling and logging

- The inline threshold script (`ci.yml` lines 77-93) guards zero denominators, prints measured figures and thresholds, and exits 1 on shortfall. It reads `totals.covered_lines`, `num_statements`, `covered_branches`, and `num_branches` from coverage.py JSON; the first CI run confirms the field names (spec Constraints & Risks).
- `CI Required Gate` (`ci.yml` lines 114-131) runs with `if: always()` and fails unless both needed jobs report `success`, so a skipped or cancelled dependency fails the gate.

---

## Test Quality Audit

No test module changed. The evidence shows the existing suite passing under the new parallel launcher both at the `Phase 0 baseline` and at final QC, with identical per-file coverage.

### Reviewed test and QA artifacts

- `evidence/regression-testing/launcher-fail-before.2026-12-02T13-16.md` — fail-before run, exit 4 (`unrecognized arguments: -n`), matches the expected code.
- `evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md` — `Phase 0 baseline`, 417 passed, 64.29% / 44.13%.
- `evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md` — final full run, 417 passed, 64.29% / 44.13%.
- `evidence/qa-gates/final-launcher-plain.2026-12-02T13-32.md` — AC-12 pass-after, exit 0.
- `evidence/qa-gates/coverage-comparison.2026-12-02T13-32.md` — per-file row diff exit 0.
- `evidence/qa-gates/final-qc-python-static.2026-12-02T13-30.md` — Black, Ruff, Pyright clean.
- `evidence/qa-gates/scope-check.2026-12-02T13-33.md`, `repo-hygiene-check.2026-12-02T13-25.md`, `link-check.2026-12-02T13-30.md`, `ci-yaml-static-check.2026-12-02T13-24.md`, `devcontainer-yaml-static-check.2026-12-02T13-24.md` — static acceptance checks; the reviewer re-verified the history-based checks at the committed head.

### Quality assessment prompts

- **Determinism:** Identical results and coverage across two parallel runs with 24 workers.
- **Isolation:** Unchanged; no test edits.
- **Speed:** 5.26 s with coverage for 417 tests.
- **Diagnostics:** The CI threshold step prints both figures and thresholds; the gate job prints each needed job's result.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | PASS | `ci.yml` contains no `secrets.` reference and no Codecov step; no `.env` file added. |
| No unsafe subprocess or command construction | PASS | Workflow `run:` blocks use only fixed commands; `${{ }}` expressions feed `env:` rather than being interpolated into script text (`ci.yml` lines 121-123). |
| Input validation at boundaries | PASS | Threshold script handles zero denominators. |
| Error handling remains explicit | PASS | Gate job exits 1 unless every needed job succeeded; no `pwsh` steps, so the `$LASTEXITCODE` rule in `.claude/rules/ci-workflows.md` does not apply. |
| Configuration / path handling is safe | PASS | `permissions: contents: read`; `.gitignore` additions are anchored to the root; the managed block is unchanged. |
| Push-down integrity | PASS | `git diff --name-only 9550ea3 HEAD` lists no `.push-down-manifest.json` and no manifest key (the two `.claude/agent-memory/prd-feature/` files are not manifest keys); the manifest change in `9550ea3` is backed by `artifacts/claude-customizations/push-down-20261202T125222Z.json`. |

---

## Research Log

No external research was required. The review relied on the repository research record (`research/2026-12-02T13-05-harness-baseline-integration-research.md`) and on direct inspection of the changed files.

---

## Verdict

The change is correct and complete with respect to every locally verifiable acceptance criterion, and the local toolchain and launcher evidence is clean. The only Blocker is the policy requirement that a modified workflow have a green run against the branch head; it is classified `awaiting_ci` and requires no code change. The two Minor findings (duplicated threshold figures and the missing AC-25 evidence artifact) do not block the pull request.

Recommendation: Conditional Go, contingent on workflow `CI` concluding `success` on the PR head (AC-08, AC-09) and on recording the push-down integration verdict for AC-25.
