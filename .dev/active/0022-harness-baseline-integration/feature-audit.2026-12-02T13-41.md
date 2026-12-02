# Feature Audit: harness-baseline-integration (#22)

---

**Audit Date:** 2026-12-02
**Feature Folder:** `.dev/active/0022-harness-baseline-integration`
**Base Branch:** `main`
**Head Branch:** `feature/harness-baseline-integration-22`
**Work Mode:** `full-feature`
**Audit Type:** Initial acceptance review (concurrent mode)

---

## Scope and Baseline

- **Base branch:** `main` (`origin/main` at commit `6185eaef8089655a6176225b5fadd6885dd9f9c4`)
- **Head branch/commit:** `feature/harness-baseline-integration-22` (commit `a25b5307f871121660917c273fede2383ec1a688`)
- **Merge base:** `6185eaef8089655a6176225b5fadd6885dd9f9c4`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-02 13:39 UTC at the reviewed head)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0022-harness-baseline-integration/evidence/**`
  - Additional evidence: reviewer check-only git commands at the committed head (listed per criterion)
- **Feature folder used:** `.dev/active/0022-harness-baseline-integration`
- **Requirements source:** `spec.md` and `user-story.md` (both carry the same AC-01 to AC-26 checkbox list)
- **Work mode resolution note:** `issue.md` line 10 states `- Work Mode: full-feature` explicitly.
- **Scope note:** The audit covers the full branch diff `6185eae..a25b530`, including the owner's TypeScript pack push-down commit `9550ea3`. AC-08 and AC-09 are CI-dependent and AC-26 is a merge-time check; the CI run on the PR head was not available at review time (concurrent mode).

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0022-harness-baseline-integration/spec.md` — primary source
- `.dev/active/0022-harness-baseline-integration/user-story.md` — secondary source (identical AC list)

### Acceptance criteria

1. AC-01: A root `CLAUDE.md` exists and its first line is exactly `@AGENTS.md`.
2. AC-02: `CLAUDE.md` contains a `## Coverage Thresholds` section with one line in the form `Line coverage >= NN%` and a separate line in the form `Branch coverage >= NN%`; no comparator-form coverage statement appears earlier in the file; and `Get-FeatureReviewCoverageThreshold` in `.claude/hooks/feature-review-coverage-thresholds.ps1`, run against the root `CLAUDE.md`, returns the line and branch figures stated on those lines.
3. AC-03: The thresholds stated in `CLAUDE.md` satisfy the Q9 decision rule against the `Phase 0 baseline` evidence: each metric states the default (85% line, 75% branch) when the measured figure meets it, and otherwise states the measured figure rounded down, labeled interim, with the evidence artifact path cited.
4. AC-04: `CLAUDE.md` contains a `## Compliance Reading Order` section listing, in order, `CLAUDE.md`, `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/rules/python-suppressions.md`, `.claude/rules/powershell.md`, and `.claude/rules/tonality.md`, and listing `.claude/rules/typescript.md` and `.claude/rules/typescript-suppressions.md` as applying when TypeScript files are added.
5. AC-05: `CLAUDE.md` contains `## Architecture`, `## Toolchain`, `## Trunk and CI`, and `## Repository Hygiene` sections; `## Toolchain` contains the command `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest`; `## Trunk and CI` states that `main` is the trunk and names `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`, and `Enforce Python coverage thresholds`.
6. AC-06: `.github/workflows/ci.yml` declares `name: CI`; triggers `push` to `main`, `pull_request` to `main` and `epic/**`, and `workflow_dispatch`; a job named `quality-checks7 / Code Quality & Tests (3.13)` on Python 3.13 and Poetry 2.5.1 that runs `black --check .`, `ruff check --no-fix`, `pyright`, `pytest -n auto` with `--cov --cov-branch` writing `artifacts/python/coverage.json` and `artifacts/python/lcov.info`, and a step named `Enforce Python coverage thresholds` using the figures stated in `CLAUDE.md`; a job named `CI full run` that needs the quality job; and a job named `CI Required Gate` with `if: always()` that needs both jobs. The file contains no `codecov` reference and no `secrets.` reference.
7. AC-07: `.github/workflows/devcontainer-ci.yml` triggers only on `workflow_dispatch` and on `pull_request` restricted by `paths` to `.devcontainer/**`.
8. AC-08: [CI-dependent] On the pull-request head into `main`, workflow `CI` completes with conclusion `success` for event `pull_request`; `gh pr checks` reports `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate` in bucket `pass`; and no check on the head is in bucket `fail`, `cancel`, or `pending`.
9. AC-09: [CI-dependent] In that `CI` run, the step `Enforce Python coverage thresholds` concludes `success`.
10. AC-10: `pyproject.toml` declares `pytest-xdist` under `[tool.poetry.group.dev.dependencies]`, `poetry.lock` contains a `pytest-xdist` package entry, and `env -u VIRTUAL_ENV poetry check --lock` exits 0.
11. AC-11: `pytest.ini` does not exist; `pyproject.toml` contains `[tool.pytest.ini_options]` with `testpaths = ["tests"]`, registered `integration` and `golden` markers, and `addopts` containing `--cov-report=lcov:artifacts/python/lcov.info` and `--cov-report=json:artifacts/python/coverage.json` and not containing `-n`; and `[tool.coverage.run]` with `source = ["quicken_helper"]`, `branch = true`, and `relative_files = true`. No coverage `omit` or `exclude` entry names a path under `quicken_helper/`.
12. AC-12: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` exits 0.
13. AC-13: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing` exits 0 and writes `artifacts/python/lcov.info` and `artifacts/python/coverage.json`; the numeric line and branch coverage of the `Phase 0 baseline` run and of the final QA run are recorded in feature evidence under `evidence/<kind>/`; and the final figures are at or above the thresholds stated in `CLAUDE.md`.
14. AC-14: `poetry run black --check .`, `poetry run ruff check --no-fix`, and `poetry run pyright` each exit 0, and Pyright reports 0 errors.
15. AC-15: `pyproject.toml` contains `[tool.black] extend-exclude` matching `.claude`, `.agents`, `.codex`, and `artifacts`; `[tool.ruff] extend-exclude` listing `.claude`, `.agents`, `.codex`, and `artifacts` with `force-exclude = true`; and `[tool.pyright] exclude` containing `.claude`, `.agents`, `.codex`, `artifacts`, and `.dev`, with no `diagnosticMode` key.
16. AC-16: No covered file (extensions `.py .ps1 .psm1 .ts .tsx .js .cjs .mjs .cs .sh .bats`) added or modified in `git diff --name-only <base>...HEAD`, including the files added by commit `9550ea3`, has more than 800 logical lines; `git diff --name-only <base>...HEAD -- tests/gui_viewers/test_merge_tab.py quicken_helper/gui_viewers/merge_tab.py` prints nothing; and `config/file-size-baseline.json` does not exist.
17. AC-17: `.github/drm-copilot/ci-required-checks.json` does not exist.
18. AC-18: Each document assigned to archiving under Behavior item 10 is absent from its original path and present under `docs/archive/` with an `.archive.md` name, and `AGENT_C_SUMMARY.md` is present as `docs/archive/agent-c-summary.archive.md`.
19. AC-19: `docs/README.md` and `docs/developer-tooling.md` reference `CLAUDE.md` and the launcher command, and contain no reference to `pytest.ini`, `docs/unit-test-policy.md`, `pip install -e .`, or Python 3.10.
20. AC-20: Every relative link target in a Markdown file under `docs/` (excluding `docs/archive/`), under `.github/`, or at the repository root resolves to an existing file.
21. AC-21: `.dev/potential/` contains entries created through `new_potential_entry` for: unit-test policy `tmp_path` removal (recording that `tests/gui_viewers/test_merge_tab.py` is deferred because the owner has decided to replace the Tk interface); Phase 12.1 cross-reference registry; Phase 12.2 background tasks and progress hooks; Phase 12.3 configurable pipelines; the missing `scripts/` validators; and, only when `CLAUDE.md` states an interim threshold, a coverage threshold increase.
22. AC-22: `.gitignore` contains the lines listed under Behavior item 9 after the `# END drm-copilot managed ignores` line, and the managed block is unchanged; `git ls-files` prints nothing for `.coverage`, `pyright.log`, `pyright_errors.txt`, `gui_errors.txt`, `artifacts/orchestration/orchestrator-state.json`, and `artifacts/test-execution/run-scope.pytest.json`; `git check-ignore` exits 0 for each of those paths; every path printed by `git ls-files artifacts` is under `artifacts/claude-customizations/`; and `artifacts/claude-customizations/push-down-20261202T122632Z.json` and `artifacts/claude-customizations/push-down-20261202T125222Z.json` are tracked.
23. AC-23: `git diff --name-only <base>...HEAD -- quicken_helper tests` prints nothing.
24. AC-24: `git diff --name-only 9550ea3 HEAD` prints no path that is listed in `.push-down-manifest.json` and does not print `.push-down-manifest.json`; the TypeScript pack files `.claude/rules/typescript.md`, `.claude/rules/typescript-suppressions.md`, and `.claude/agents/typescript-engineer.md` are present in `git diff --name-only <base>...HEAD`; and `artifacts/claude-customizations/push-down-20261202T125222Z.json` is tracked.
25. AC-25: The `validate_push_down_integration` verdict is `pass` on the final branch head.
26. AC-26: The pull request targets base `main`, and the commits of `origin/master` and `origin/refactor/typed-data-model` at merge time equal the commits recorded in the Phase 0 evidence.

The `user-story.md` list is identical in numbering and text (26 checkbox items).

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC-01 root `CLAUDE.md` imports `AGENTS.md` | PASS | `CLAUDE.md` line 1 is `@AGENTS.md` | Read `CLAUDE.md` | Verified at head. |
| 2 | AC-02 parseable threshold lines | PASS | `CLAUDE.md` lines 11-12; no earlier comparator statement; hook returns Line=64, Branch=44, source `claude-md` | `evidence/qa-gates/claude-md-threshold-check.2026-12-02T13-21.md` | `CLAUDE.md` unchanged since that check (single commit `a25b530`). |
| 3 | AC-03 Q9 decision rule | PASS | Baseline 64.29% / 44.13% -> interim 64 / 44, labeled interim, artifact path cited on each line | `evidence/other/coverage-threshold-decision.2026-12-02T13-20.md` | Rounded down correctly. |
| 4 | AC-04 compliance reading order | PASS | `CLAUDE.md` lines 16-28 list the seven files in order and the TypeScript pair as conditional | Read `CLAUDE.md` | |
| 5 | AC-05 required sections and names | PASS | `## Architecture`, `## Toolchain` (launcher command line 53), `## Trunk and CI` (lines 61-65), `## Repository Hygiene` | Read `CLAUDE.md` | |
| 6 | AC-06 CI workflow shape | PASS | `ci.yml` lines 1-131: name, triggers, job names, Python 3.13, Poetry 2.5.1, Black/Ruff `--no-fix`/Pyright, `pytest -n auto --cov --cov-branch` writing both reports, threshold step 64/44, `CI full run` needs quality, `CI Required Gate` `if: always()` needs both; no `codecov`, no `secrets.` | Read `.github/workflows/ci.yml`; `evidence/qa-gates/ci-yaml-static-check.2026-12-02T13-24.md` | |
| 7 | AC-07 Dev Container triggers | PASS | `devcontainer-ci.yml` `on:` holds only `workflow_dispatch` and `pull_request.paths: [".devcontainer/**"]` | `git diff 6185eae..HEAD -- .github/workflows/devcontainer-ci.yml` | |
| 8 | AC-08 CI green on PR head | UNVERIFIED | No CI run available at review time (PR-context `CI status (HEAD)`: not available) | `gh pr checks` (orchestrator, S9) | CI-dependent; verified by the orchestrator at S9. |
| 9 | AC-09 threshold step concludes success | UNVERIFIED | Local figures 64.29% / 44.13% meet 64 / 44; CI result not yet available | CI run (orchestrator, S9) | CI-dependent. |
| 10 | AC-10 `pytest-xdist` declared and locked | PASS | `pyproject.toml` dev group `pytest-xdist = "^3.8.0"`; `poetry.lock` changed; `poetry check --lock` exit 0 | `evidence/other/poetry-check-lock.2026-12-02T13-16.md`; `git diff 6185eae..HEAD -- pyproject.toml` | |
| 11 | AC-11 pytest/coverage configuration | PASS | `pytest.ini` absent; `[tool.pytest.ini_options]` and `[tool.coverage.run]` as specified; no `omit`/`exclude` | `ls pytest.ini` (absent); `git diff 6185eae..HEAD -- pyproject.toml` | |
| 12 | AC-12 launcher exits 0 | PASS | Exit 0, 417 passed; fail-before exit 4 recorded | `evidence/qa-gates/final-launcher-plain.2026-12-02T13-32.md`; `evidence/regression-testing/launcher-fail-before.2026-12-02T13-16.md` | |
| 13 | AC-13 coverage run, figures recorded, thresholds met | PASS | Exit 0; reports written; baseline and final 64.29% / 44.13% recorded; at or above 64 / 44 | `evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`; `evidence/qa-gates/final-qc-pytest.2026-12-02T13-31.md`; `ls artifacts/python/` | |
| 14 | AC-14 static toolchain clean | PASS | Black exit 0, Ruff exit 0, Pyright 0 errors | `evidence/qa-gates/final-qc-python-static.2026-12-02T13-30.md` | |
| 15 | AC-15 lint scope | PASS | `pyproject.toml` lines for `extend-exclude`, `force-exclude = true`, Pyright `exclude` lines 101-113; no `diagnosticMode` | Read `pyproject.toml` | |
| 16 | AC-16 file size | PASS | No covered-extension file in the added/modified set; merge-tab files untouched; `config/file-size-baseline.json` absent | `git diff --name-only --diff-filter=AM 6185eae..HEAD` filtered by extension (no match); `ls config/file-size-baseline.json` (absent) | |
| 17 | AC-17 no CI data file | PASS | `.github/drm-copilot/ci-required-checks.json` absent | `ls .github/drm-copilot/ci-required-checks.json` | |
| 18 | AC-18 legacy documents archived | PASS | Twelve R100 renames into `docs/archive/*.archive.md`, including `AGENT_C_SUMMARY.md` -> `docs/archive/agent-c-summary.archive.md`; the two `code-change.instructions.md` files have identical content (blob `018e64f`) and distinct archive names | `git diff --name-status -M 6185eae..HEAD`; `git rev-parse` of the four blobs | |
| 19 | AC-19 docs updated | PASS | Both files link `CLAUDE.md` and state the launcher command; removed references to `pytest.ini`, `docs/unit-test-policy.md`, `pip install -e .`, Python 3.10 | `git diff 6185eae..HEAD -- docs/README.md docs/developer-tooling.md`; `evidence/other/task-check.P3-T5.*`, `task-check.P3-T6.*` | |
| 20 | AC-20 relative links resolve | PASS | 11 relative targets, 0 unresolved | `evidence/qa-gates/link-check.2026-12-02T13-30.md` | No Markdown remains under `.github/`. |
| 21 | AC-21 potential entries | PASS | Seven entries under `.dev/potential/2026-12-02-*.md` cover all required topics plus import-time logging; tmp-path entry line 20 records the Tk deferral; no template placeholder text remains | `grep -l` placeholder scan (exit 1, no matches); Grep of the tmp-path entry; `evidence/other/task-check.P3-T2.2026-12-02T13-27.md` | Creation through `new_potential_entry` is attested by the executor evidence. |
| 22 | AC-22 repository hygiene | PASS | `.gitignore` additions after managed block only; the six paths untracked; `git ls-files artifacts` lists only the two push-down records | `git ls-files <six paths>` (empty); `git ls-files artifacts`; `evidence/qa-gates/repo-hygiene-check.2026-12-02T13-25.md` | Re-verified at head. |
| 23 | AC-23 no product or test change | PASS | No path under `quicken_helper/` or `tests/` in the diff | `git diff --name-status -M 6185eae..HEAD` | |
| 24 | AC-24 push-down integrity | PASS | `git diff --name-only 9550ea3 HEAD` lists no `.push-down-manifest.json` and no manifest key (the two `.claude/agent-memory/prd-feature/` files are not manifest keys); TypeScript pack files present in the branch diff; record tracked | `git diff --name-only 9550ea3 HEAD`; Grep `.push-down-manifest.json` for `agent-memory`; `git ls-files artifacts` | |
| 25 | AC-25 push-down integration verdict | UNVERIFIED | Orchestrator reports verdict `pass` at the reviewed head; no feature evidence artifact records it, and the reviewer has no access to the tool | `validate_push_down_integration` (orchestrator-run) | Record the verdict in feature evidence before check-off. |
| 26 | AC-26 PR base and branch refs at merge | UNVERIFIED | Phase 0 references recorded in `evidence/baseline/branch-refs.2026-12-02T13-16.md` | Merge-time comparison (orchestrator) | Merge-time check. |

---

## Summary

**Overall Feature Readiness:** NEEDS REVISION (awaiting CI; no code change required)

**Criteria summary:**
- **PASS:** 22 criteria
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 4 criteria (AC-08, AC-09, AC-25, AC-26)
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. AC-08 and AC-09: no `CI` run on the PR head yet; the modified workflows also trigger the Blocking policy rule `modified-workflow-needs-green-run` (classified `awaiting_ci`).
2. AC-25: the `validate_push_down_integration` verdict is reported but not recorded in feature evidence.
3. AC-26: merge-time check, outstanding by design.

**Recommended follow-up verification steps:**

1. At S9, confirm workflow `CI` concludes `success` for event `pull_request` on the PR head with the three named checks in bucket `pass` and the step `Enforce Python coverage thresholds` successful; then check off AC-08 and AC-09.
2. Record the `validate_push_down_integration` verdict with the head SHA in an evidence artifact under `evidence/qa-gates/`, then check off AC-25.
3. At merge, compare `origin/master` and `origin/refactor/typed-data-model` with `evidence/baseline/branch-refs.2026-12-02T13-16.md` for AC-26.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** may be checked off in the authoritative source file(s) if they are represented as markdown checkboxes and are not already checked.
- Criteria evaluated as **PARTIAL**, **FAIL**, or **UNVERIFIED** must remain unchecked.

### Acceptance Criteria Status

- Source: `.dev/active/0022-harness-baseline-integration/spec.md`, `.dev/active/0022-harness-baseline-integration/user-story.md`
- Total AC items: 26 per file
- Checked off (delivered): 22 per file
- Remaining (unchecked): 4 per file
- Items remaining: AC-08 (CI green on PR head), AC-09 (threshold step success), AC-25 (push-down integration verdict), AC-26 (PR base and branch refs at merge)

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0022-harness-baseline-integration/spec.md` | 26 | 22 | 4 | Checkbox-backed |
| `.dev/active/0022-harness-baseline-integration/user-story.md` | 26 | 22 | 4 | Checkbox-backed |

No source-file checkbox change was made in this review: all 22 PASS criteria were already checked by the executor, and the four UNVERIFIED criteria remain unchecked.
