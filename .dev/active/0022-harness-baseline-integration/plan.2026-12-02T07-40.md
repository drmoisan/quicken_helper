# 2026-12-02-harness-baseline-integration - Plan

- **Issue:** #22
- **Parent (optional):** none
- **Owner:** drmoisan
- **Last Updated:** 2026-12-02T14-40
- **Status:** Draft
- **Version:** 0.3
- **Work Mode:** full-feature
- **Spec:** `.dev/active/0022-harness-baseline-integration/spec.md` (acceptance criteria AC-01 to AC-26)
- **Research:** `.dev/active/0022-harness-baseline-integration/research/2026-12-02T13-05-harness-baseline-integration-research.md` (Q9 sequencing)

## Required References

- Policy reading order: `.claude/skills/policy-compliance-order/SKILL.md`; rules `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/rules/ci-workflows.md`, `.claude/rules/tonality.md`.
- Tool routes, the test-execution launcher, Poetry forms, command-text restrictions, and CI facts: `.claude/skills/execution-environment/SKILL.md`. This plan does not restate them.
- Evidence conventions: `.claude/skills/evidence-and-timestamp-conventions/SKILL.md`. `FEATURE` is `.dev/active/0022-harness-baseline-integration`.

## Execution Terms

- `SCRATCH` resolves to `<session scratchpad>/issue-22/`; helper scripts are named `issue-22-<purpose>.<ext>`. Artifacts record the token `SCRATCH`, never a host path.
- Runtime tiers: pytest=CURRENT (`FEATURE/evidence/baseline/test-cadence-tier.2026-12-02T12-59.md`). The `Phase 0 baseline` and the final QA loop are local full runs; phase gates run selections.
- Every evidence artifact is `<name>.<timestamp>.md` with the UTC write time, and carries `Timestamp:`, `Command:`, `EXIT_CODE:`, and `Output Summary:`; no absolute path, host name, or user name.
- The executor does not commit. The orchestrator commits after execution. Checks that read committed history are re-run by the orchestrator on the committed head.
- `BASE` is the output of `git merge-base origin/main HEAD`. `TSPACK` is the commit derived by `git log -1 --format=%H --fixed-strings --grep=` with the subject `Add typescript harness` (the owner's TypeScript pack push-down).
- Task check after every task, phase gates, and the final QA loop follow `## Test Cadence (Mandatory)` of `.claude/skills/atomic-plan-contract/SKILL.md`. No file under `quicken_helper/` or `tests/` is a changed file in this plan, and no test reads the changed configuration or Markdown paths, so each task selection and each phase-gate union is "no selected tests" unless a task states otherwise.

## Orchestrator-Owned Steps

- Before execution: the five `.dev/potential/` entries were created through `new_potential_entry` with the short names `unit-test-policy-tmp-path-removal`, `phase-12-cross-reference-registry`, `phase-12-background-tasks-progress-hooks`, `phase-12-configurable-pipelines`, and `missing-scripts-validators` (files exist as template bodies dated 2026-12-02).
- Before execution: resolve the policy-audit, code-review, and feature-audit templates through `resolve_policy_audit_template_asset` (selectors `template`, `code-review-template`, `feature-audit-template`) and place them under `SCRATCH/templates/` for [P4-T6], because `.dev/templates/policy_audit/` does not exist in this repository.
- Conditional, after [P1-T1]: create `coverage-threshold-increase` through `new_potential_entry` only when the executor stops with the interim-threshold report.
- After the pull request exists: AC-08 and AC-09 (CI on the pull-request head), AC-25 (`validate_push_down_integration` on the final head), AC-26 (base `main` and unchanged `origin/master` and `origin/refactor/typed-data-model` at merge time), and re-running the committed-history checks of [P4-T5] on the committed head.

## Stop Conditions

- **Parallel-only failures.** If any launcher run reports a failing or erroring test, the executor does not reduce workers, does not pass `-p no:xdist`, and does not modify any file under `quicken_helper/` or `tests/` (spec non-goal, AC-23). It stops, reports `BLOCKED` with the failing test node identifiers and the failure output, and records them in the run's artifact, so the orchestrator can decide scope.
- **Interim threshold.** [P1-T1] stops with `BLOCKED: coverage-threshold-increase entry required` when either metric is below its default.
- **Missing reports.** A coverage run that does not write `artifacts/python/coverage.json` and `artifacts/python/lcov.info` stops with `BLOCKED` and the run output.
- **Launcher exit 75.** A queue timeout; re-run after the lock holder finishes and record it as a queue timeout.

## Implementation Plan (Atomic Tasks)

### Phase 0 — Baseline Capture and Test-Infrastructure Prerequisite

- [x] [P0-T1] Capture the static baselines in three artifacts under `FEATURE/evidence/baseline/`: `black-baseline.<timestamp>.md` (Black check over `.`), `ruff-baseline.<timestamp>.md` (Ruff check with `--no-fix`), and `pyright-baseline.<timestamp>.md` (Pyright), each run through the Poetry form of the execution-environment brief.
  - Acceptance: Black records exit 0 and its summary `would be left unchanged`; the Ruff artifact records `EXIT_CODE: 1` and `ExpectedExitCode: 1` with 17 findings, every one UP038 under `.claude/lib/docs/python/`, as the expected baseline result rather than a failure (these findings leave lint scope in [P1-T4], before the first phase gate); Pyright records exit 0 and its `0 errors` summary. A result that differs from these observations is recorded as found and reported in the return; the task does not fix any finding.
- [x] [P0-T2] Record the branch references in `FEATURE/evidence/baseline/branch-refs.<timestamp>.md`: after `git fetch origin`, the full commit ids of `origin/master`, `origin/refactor/typed-data-model`, and `origin/main`, the `BASE` id, and the `TSPACK` id with its subject.
  - Acceptance: five 40-character ids are recorded; `origin/main` equals `origin/refactor/typed-data-model` or the difference is reported. This artifact is the AC-26 reference for the orchestrator.
- [x] [P0-T3] Run the pytest launcher suite once before any change and record it in `FEATURE/evidence/regression-testing/launcher-fail-before.<timestamp>.md` as fail-before evidence for AC-12, with `ExpectedExitCode: 4`.
  - Acceptance: `EXIT_CODE: 4` and the `unrecognized arguments: -n` diagnostic are recorded; any other exit code is reported in the return.
- [x] [P0-T4] Apply the test-infrastructure prerequisite (spec Behavior item 6) in `pyproject.toml`, `poetry.lock`, and `pytest.ini`: add `pytest-xdist` to `[tool.poetry.group.dev.dependencies]` with `env -u VIRTUAL_ENV poetry add --group dev pytest-xdist`; add `[tool.pytest.ini_options]` with `testpaths = ["tests"]`, markers `integration` and `golden`, and `addopts` holding exactly `--cov-report=lcov:artifacts/python/lcov.info --cov-report=json:artifacts/python/coverage.json` (no `-n`); add `[tool.coverage.run]` with `source = ["quicken_helper"]`, `branch = true`, and `relative_files = true`, and no `omit` or `exclude`; delete `pytest.ini`.
  - Acceptance: `env -u VIRTUAL_ENV poetry check --lock` exits 0 (`FEATURE/evidence/other/poetry-check-lock.<timestamp>.md`); `poetry.lock` holds a `pytest-xdist` package entry; `pytest.ini` is absent. Task check: `FEATURE/evidence/other/task-check.P0-T4.<timestamp>.md`. No other `pyproject.toml` table changes in this task.
- [x] [P0-T5] Run the `Phase 0 baseline`: the launcher pytest suite with `--cov --cov-branch --cov-report=term-missing`, once, and record `FEATURE/evidence/baseline/pytest-coverage-baseline.<timestamp>.md`. Read the figures with a helper `SCRATCH/issue-22-coverage-summary.py` run through Poetry, which prints the totals (`covered_lines`/`num_statements`, `covered_branches`/`num_branches`, and their percentages to two decimals) and the per-file line and branch percentages of `artifacts/python/coverage.json`.
  - Acceptance: exit 0; `Output Summary:` records the passed, failed, and skipped counts, repo-wide line and branch percentages, and the per-file table for every file under `quicken_helper/`; `artifacts/python/lcov.info` and `artifacts/python/coverage.json` exist after the run. Stop conditions `Parallel-only failures` and `Missing reports` apply.

### Phase 1 — Coverage Threshold Decision, Root CLAUDE.md, and Lint Scope

- [x] [P1-T1] Decide the thresholds from the `Phase 0 baseline` (the greatest `FEATURE/evidence/baseline/pytest-coverage-baseline.*.md`) by the spec Behavior item 2 rule and record `FEATURE/evidence/other/coverage-threshold-decision.<timestamp>.md` with the measured line figure L and branch figure B.
  - Branch A (L >= 85 and B >= 75): the thresholds are 85 line and 75 branch; no entry is needed; continue.
  - Branch B (either metric below its default): each metric below its default takes its measured figure rounded down to an integer, labeled interim with the baseline artifact path cited; a metric that meets its default keeps the default. Record the figures, then stop with `BLOCKED: coverage-threshold-increase entry required` so the orchestrator creates the entry before [P1-T2] (orchestrator action required).
  - Acceptance: the artifact names the branch taken, L, B, the two threshold integers, and the baseline artifact path.
- [x] [P1-T2] Create `CLAUDE.md` at the repository root per spec Behavior item 1: first line exactly `@AGENTS.md`; then `## Coverage Thresholds` with the two lines `- Line coverage >= <line threshold>%` and `- Branch coverage >= <branch threshold>%` from [P1-T1] (an interim figure carries the interim label and the baseline artifact path after the percent sign); then `## Compliance Reading Order` (the eight rule paths in spec order, with `.claude/rules/typescript.md` and `.claude/rules/typescript-suppressions.md` stated as applying when TypeScript files are added), `## Architecture`, `## Toolchain` (including `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` and the report paths `artifacts/python/lcov.info` and `artifacts/python/coverage.json`), `## Trunk and CI` (`main` is the trunk; `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`, `Enforce Python coverage thresholds`), and `## Repository Hygiene`.
  - Acceptance: no coverage figure in comparator form precedes `## Coverage Thresholds`; no combined line-and-branch statement exists; `AGENTS.md` is unchanged. Task check: `FEATURE/evidence/other/task-check.P1-T2.<timestamp>.md`.
- [x] [P1-T3] Verify the thresholds through the hook function: a script `SCRATCH/issue-22-threshold-check.sh` runs PowerShell 7 on `SCRATCH/issue-22-threshold-check.ps1`, which dot-sources `.claude/hooks/feature-review-coverage-thresholds.ps1`, passes the text of `CLAUDE.md` to `Get-FeatureReviewCoverageThreshold`, and prints `Line`, `Branch`, `LineSource`, and `BranchSource`. Record `FEATURE/evidence/qa-gates/claude-md-threshold-check.<timestamp>.md`.
  - Acceptance: both sources print `claude-md`, and `Line` and `Branch` equal the [P1-T1] figures (AC-02, AC-03).
- [x] [P1-T4] Apply the lint scope of Behavior item 7 in `.dev/active/0022-harness-baseline-integration/spec.md` to `pyproject.toml`: `[tool.black]` `extend-exclude = '^/(\.claude|\.agents|\.codex|artifacts)/'`; `[tool.ruff]` `extend-exclude` listing `.claude`, `.agents`, `.codex`, `artifacts` and `force-exclude = true` (`fix = true` kept); `[tool.pyright]` without `diagnosticMode` and with `.claude`, `.agents`, `.codex`, `artifacts`, `.dev` appended to `exclude`. This task precedes the Phase 1 gate so that the repository-wide Ruff stage of [P1-T5] no longer sees the 17 baseline UP038 findings under `.claude/lib/docs/python/`.
  - Acceptance: Ruff check with `--no-fix` exits 0 and prints `All checks passed!`; Black check exits 0 with `would be left unchanged`; Pyright prints `0 errors` (AC-14 interim, AC-15). Task check: `FEATURE/evidence/other/task-check.P1-T4.<timestamp>.md`; selection "no selected tests" (no test reads `pyproject.toml`).
- [x] [P1-T5] [phase-gate] Run the phase gate for Phase 1 over `CLAUDE.md` and `pyproject.toml` (stages 1 to 6 repository-wide; unit stage "no selected tests"; architecture and contract stages recorded as not defined in this repository) and record `FEATURE/evidence/qa-gates/phase-gate.P1.<timestamp>.md`.

### Phase 2 — CI Workflows and Repository Hygiene

- [x] [P2-T1] Rewrite `.github/workflows/ci.yml` per spec Behavior item 3: `name: CI`; triggers `push` to `main`, `pull_request` to `main` and `epic/**`, `workflow_dispatch`; `permissions: contents: read`; job id `quality-checks` named `quality-checks7 / Code Quality & Tests (3.13)` (checkout, Python 3.13, Poetry 2.5.1, in-project `.venv` cache keyed on the Python version and `poetry.lock`, install with `dev,lint`, Black check, Ruff with `--no-fix`, Pyright, creation of `artifacts/python`, pytest with `-n auto -m "not integration and not golden" --cov --cov-branch --cov-report=term-missing` and the XML, JSON, and LCOV outputs, a step named `Enforce Python coverage thresholds` that reads the totals of `artifacts/python/coverage.json` in an inline Python script with the [P1-T1] figures and exits non-zero below either, and an `if: always()` upload named `python-coverage`); job id `full-run-marker` named `CI full run` needing the quality job; job id `ci-required-gate` named `CI Required Gate` with `if: always()`, needing both jobs, failing unless every needed result is `success`. No `pwsh` step, no Codecov step, no secret reference.
  - Acceptance: verified by [P2-T2].
- [x] [P2-T2] Verify `.github/workflows/ci.yml` statically with `SCRATCH/issue-22-check-ci-yaml.py` run through Poetry (PyYAML is in `poetry.lock`; PyYAML reads the `on` key as boolean `True`, so the helper reads both). It asserts every AC-06 element: workflow name, triggers and branches, the three job names, `needs` sets, `if: always()`, Python 3.13 and Poetry 2.5.1, the four tool commands, the three report paths, the step name, threshold values equal to `CLAUDE.md`, and absence of `codecov` and `secrets.` (case-insensitive). Record `FEATURE/evidence/qa-gates/ci-yaml-static-check.<timestamp>.md`, noting that the first real execution is the pull-request CI run (AC-08, AC-09 pending CI).
  - Acceptance: the helper exits 0 and prints one PASS line per asserted element.
- [x] [P2-T3] Restrict `.github/workflows/devcontainer-ci.yml` triggers to `workflow_dispatch` and `pull_request` with `paths: [".devcontainer/**"]` (spec Behavior item 4), leaving job `build` unchanged; extend `SCRATCH/issue-22-check-ci-yaml.py` with a check that the trigger set is exactly those two and the path filter is exactly `.devcontainer/**`, and record the run in `FEATURE/evidence/qa-gates/devcontainer-yaml-static-check.<timestamp>.md`.
  - Acceptance: the helper exits 0 (AC-07).
- [x] [P2-T4] Apply repository hygiene (spec Behavior item 9): append the eleven repository-owned lines after `# END drm-copilot managed ignores` in `.gitignore` with the managed block unchanged; untrack with `git rm --cached` the files `.coverage`, `pyright.log`, `pyright_errors.txt`, `gui_errors.txt`, `artifacts/orchestration/orchestrator-state.json`, and `artifacts/test-execution/run-scope.pytest.json`, leaving each on disk (`artifacts/orchestration/orchestrator-state.json` is the live checkpoint). Record `FEATURE/evidence/qa-gates/repo-hygiene-check.<timestamp>.md`.
  - Acceptance: `git ls-files` prints nothing for the six paths; `git check-ignore` exits 0 for each; each still exists on disk; `git ls-files artifacts` prints only paths under `artifacts/claude-customizations/`, including both push-down records (a tracked path elsewhere under `artifacts/` stops the task with `BLOCKED` and the path list); `git diff BASE -- .gitignore` shows only added lines after the managed block (AC-22).
- [x] [P2-T5] [phase-gate] Run the phase gate for Phase 2 over `.github/workflows/ci.yml`, `.github/workflows/devcontainer-ci.yml`, and `.gitignore` (stages 1 to 6 repository-wide; unit stage "no selected tests") and record `FEATURE/evidence/qa-gates/phase-gate.P2.<timestamp>.md`.

### Phase 3 — Legacy Documents and Potential Entries

- [x] [P3-T1] Archive the first document group with `git mv` into `docs/archive/`: `docs/agent-f-work.agent.md`, `docs/agent-g-work.agent.md`, `docs/agent-h-work.agent.md`, `docs/agent-i-work.agent.md` (each as `<name>.agent.archive.md`), `docs/unit-test-policy.md` as `unit-test-policy.archive.md`, `docs/code-change.instructions.md` as `code-change.instructions.docs.archive.md`, `.github/code-change.instructions.md` as `code-change.instructions.github.archive.md`, `.github/copilot-instructions.md` as `copilot-instructions.archive.md`, `docs/code-review.md` as `code-review.archive.md`, and `AGENT_C_SUMMARY.md` as `agent-c-summary.archive.md`.
  - Acceptance: `git status --porcelain` lists ten renames; no target name collides with an existing `docs/archive/` file; the six existing archive files are unchanged.
- [x] [P3-T2] Fill the five orchestrator-created entries under `.dev/potential/` (`2026-12-02-unit-test-policy-tmp-path-removal.md`, `2026-12-02-phase-12-cross-reference-registry.md`, `2026-12-02-phase-12-background-tasks-progress-hooks.md`, `2026-12-02-phase-12-configurable-pipelines.md`, `2026-12-02-missing-scripts-validators.md`), replacing every template placeholder with content from spec Behavior item 11, research Q7, and `docs/code-remediation-phase-5-12.md` Phase 12. The `tmp_path` entry names the six non-GUI test files and records that `tests/gui_viewers/test_merge_tab.py` is deferred because the owner has decided to replace the Tk interface and must end at 800 logical lines or fewer when next modified; the validators entry names `scripts/dev_tools/validate_orchestration_artifacts.py` and `scripts/powershell/PoshQC/PoshQC.psd1`.
  - Acceptance: no entry retains the template prompts `What need or gap does this idea address?` or `Criterion 1`; each entry has a filled `## Problem / Why`, `## Proposed Behavior`, and `## Acceptance Criteria (early draft)`.
- [x] [P3-T3] Fill the `coverage-threshold-increase` entry under `.dev/potential/` when [P1-T1] took Branch B: current interim figures, the baseline artifact path, and the target 85 line and 75 branch. Skip branch (explicitly authorized): when [P1-T1] took Branch A, record `N/A - Branch A, no interim threshold` in `FEATURE/evidence/other/coverage-threshold-entry.<timestamp>.md` and verify that no file matching `.dev/potential/*coverage-threshold-increase*` exists.
  - Acceptance: exactly one of the two outcomes is recorded, consistent with the decision artifact (AC-21).
- [x] [P3-T4] Archive the second group with `git mv` after [P3-T2]: `docs/UNIT_TEST_POLICY_VIOLATIONS.md` as `docs/archive/unit-test-policy-violations.archive.md` and `docs/code-remediation-phase-5-12.md` as `docs/archive/code-remediation-phase-5-12.archive.md`.
  - Acceptance: `git status --porcelain` lists both renames; AC-18 holds for all twelve documents.
- [x] [P3-T5] Update `docs/README.md` in place: Python 3.12 or later, Poetry install, the launcher test command, links to `CLAUDE.md` and `.claude/rules/`, the current clone URL, and removal of the `docs/unit-test-policy.md`, `pip install -e .`, Python 3.10, and `requirements-dev.txt` references.
  - Acceptance: the file references `CLAUDE.md` and `run-test-suite.sh` and none of `pytest.ini`, `unit-test-policy.md`, `pip install -e .`, or `3.10` (AC-19).
- [x] [P3-T6] Update `docs/developer-tooling.md` in place: the launcher command for tests and coverage, the report paths `artifacts/python/lcov.info` and `artifacts/python/coverage.json`, the `CLAUDE.md` reference, Ruff `--no-fix` for check-only use, and removal of the `pytest.ini`, `docs/unit-test-policy.md`, and "tests are currently excluded" statements.
  - Acceptance: same token checks as [P3-T5] for this file (AC-19).
- [x] [P3-T7] Verify relative links with `SCRATCH/issue-22-check-links.py` run through Poetry over every Markdown file under `docs/` (excluding `docs/archive/`), under `.github/`, and at the repository root; record `FEATURE/evidence/qa-gates/link-check.<timestamp>.md` with the file list and each link target.
  - Acceptance: the helper exits 0 with zero unresolved targets (AC-20).
- [x] [P3-T8] [phase-gate] Run the phase gate for Phase 3 over `docs/` and `.dev/potential/` (stages 1 to 6 repository-wide; unit stage "no selected tests") and record `FEATURE/evidence/qa-gates/phase-gate.P3.<timestamp>.md`.

### Phase 4 — Final QA Loop and Self-Review

- [x] [P4-T1] Run the final static QC for Python (Black check over `.`, Ruff check with `--no-fix`, Pyright) and record one artifact `FEATURE/evidence/qa-gates/final-qc-python-static.<timestamp>.md` with each command, exit code, and finding count.
  - Acceptance: all three exit 0; Black prints `would be left unchanged`, Ruff prints `All checks passed!`, Pyright prints `0 errors` (AC-14). A failure or rewrite restarts the loop from this task.
- [x] [P4-T2] Run the final pytest gate: the launcher pytest suite with `--cov --cov-branch --cov-report=term-missing`, once, and record `FEATURE/evidence/qa-gates/final-qc-pytest.<timestamp>.md` with `Pass type: full`, `Tier: CURRENT`, `Restart reason:`, `Trigger files: none`, `Duration seconds:`, the counts, repo-wide line and branch percentages, and the per-file table from `SCRATCH/issue-22-coverage-summary.py`.
  - Acceptance: exit 0, zero failures, both report files written (AC-13). Stop condition `Parallel-only failures` applies.
- [x] [P4-T3] Run the launcher pytest suite without arguments and record `FEATURE/evidence/qa-gates/final-launcher-plain.<timestamp>.md`.
  - Acceptance: exit 0 (AC-12).
- [x] [P4-T4] Compare coverage and record `FEATURE/evidence/qa-gates/coverage-comparison.<timestamp>.md`: baseline figures from the greatest `pytest-coverage-baseline.*.md`, post-change figures from the greatest `final-qc-pytest.*.md`, the thresholds stated in `CLAUDE.md`, and the per-file delta for every file under `quicken_helper/`.
  - Acceptance: repo-wide line and branch figures are at or above the `CLAUDE.md` thresholds; no per-file or repo-wide figure drops; changed production files: none (new/changed-code coverage N/A, recorded with the AC-23 result).
- [x] [P4-T5] Verify the scope invariants on the working tree and record `FEATURE/evidence/qa-gates/scope-check.<timestamp>.md`: `git diff --name-only BASE -- quicken_helper tests` and `git status --porcelain -- quicken_helper tests` print nothing (AC-23); `git diff --name-only TSPACK` with `git status --porcelain` lists no path that is a key of `.push-down-manifest.json` and not `.push-down-manifest.json` itself (AC-24, through `SCRATCH/issue-22-check-manifest.py`); `git diff --name-only BASE` lists the three TypeScript pack files; no covered-extension file in `git diff --name-only BASE` or `git status --porcelain` exceeds 800 logical lines, and neither `tests/gui_viewers/test_merge_tab.py` nor `quicken_helper/gui_viewers/merge_tab.py` is listed (AC-16); `config/file-size-baseline.json` and `.github/drm-copilot/ci-required-checks.json` do not exist (AC-16, AC-17).
  - Acceptance: every listed check passes; the orchestrator re-runs the history-based checks on the committed head.
- [x] [P4-T6] Self-review: walk the three templates under `SCRATCH/templates/` (orchestrator-placed; absent templates stop the task with `BLOCKED`) against the branch diff from `BASE` plus the working-tree changes, and write `FEATURE/evidence/qa-gates/self-review.<timestamp>.md` with one PASS, FAIL, or N/A row per checklist item and the AC-01 to AC-26 status (AC-08, AC-09, AC-25, AC-26 recorded as pending orchestrator or CI).
  - Acceptance: no FAIL row; a FAIL is fixed, the loop is re-run from [P4-T1], and the self-review is rewritten.

## Acceptance Criteria Traceability

| AC | Task(s) or disposition |
|---|---|
| AC-01, AC-04, AC-05 | [P1-T2]; [P4-T6] |
| AC-02, AC-03 | [P1-T1], [P1-T2], [P1-T3] |
| AC-06 | [P2-T1], [P2-T2] |
| AC-07 | [P2-T3] |
| AC-08, AC-09 | Pending CI: orchestrator at S9 on the pull-request head |
| AC-10, AC-11 | [P0-T4]; [P4-T6] |
| AC-12 | [P0-T3] fail-before, [P4-T3] |
| AC-13 | [P0-T5], [P4-T2], [P4-T4] |
| AC-14 | [P1-T4], [P4-T1] |
| AC-15 | [P1-T4] |
| AC-16, AC-17, AC-23, AC-24 | [P4-T5]; orchestrator re-check on the committed head |
| AC-18 | [P3-T1], [P3-T4] |
| AC-19 | [P3-T5], [P3-T6] |
| AC-20 | [P3-T7] |
| AC-21 | Orchestrator-owned creation; [P1-T1], [P3-T2], [P3-T3] |
| AC-22 | [P2-T4] |
| AC-25 | Orchestrator-owned: `validate_push_down_integration` on the final head |
| AC-26 | [P0-T2] records the ids; orchestrator-owned merge-time comparison |

## Pre-Mortem

- Review checklists: thresholds that disagree with the baseline, a CI check name the workflow does not produce, or an added `config/file-size-baseline.json` entry would be review findings; [P1-T1] to [P1-T3] tie thresholds to the baseline, [P2-T2] asserts the names, and [P4-T5] asserts the baseline file is absent. [P4-T6] walks the three templates.
- Coverage: no production file changes, so the risk is missing numbers; [P0-T5] and [P4-T2] read numeric figures from `artifacts/python/coverage.json` and [P4-T4] compares them; a missing report stops the run (`Missing reports`). No `omit` or `exclude` entry is added.
- Mirror parity: no pushed-down path, including `AGENTS.md`, is edited ([P4-T5] checks the manifest keys); the duplicate instruction files are archived together in [P3-T1]. The execution-environment brief describes the source repository's CI and is not altered, so no brief-update task is needed.
- File size: the two legacy files above 800 lines are not touched, and the feature adds no covered-extension file; [P4-T5] measures the diff.
- Test isolation: the only test gate is one `pytest -n auto` run through the launcher per full run ([P0-T5], [P4-T2]), re-run only after a fix; no Pester (`scripts/powershell/PoshQC/PoshQC.psd1` is absent and no PowerShell file changes) and no Jest. Parallel-only failures stop the run without worker reduction or test edits.
- CI-only behavior: the suite has never run on Linux CI (tkinter, case-sensitive paths, line endings, xdist module state); [P2-T2] verifies the YAML statically, the `if: always()` upload preserves coverage for diagnosis, and AC-08 and AC-09 are confirmed by the orchestrator on the first pull-request run. `devcontainer-ci.yml` no longer reports on unrelated pull requests ([P2-T3]).
- Evidence: one artifact per command under `FEATURE/evidence/<kind>/` with the four required fields and write-time stamps; the fail-before run carries `ExpectedExitCode: 4` and the Ruff baseline `ExpectedExitCode: 1`; plan validation uses the installed MCP validator only, because `scripts/dev_tools/validate_orchestration_artifacts.py` is absent.

## Size Justification

The plan holds 29 tasks because the spec spans five independent surfaces (test infrastructure, root policy file, two workflows, repository hygiene, and twelve legacy documents with five to six potential entries), and the coverage decision must sit between the `Phase 0 baseline` and the files that state the thresholds. Each task remains a single binary outcome; merging them would combine unrelated acceptance criteria into one check.

## Open Questions / Notes

- Research Q9 sequencing is used: the prerequisite change sits in Phase 0 ([P0-T4]) between the fail-before run and the `Phase 0 baseline`. If preflight rejects a tracked-file change in Phase 0, the fallback moves [P0-T4] and [P0-T5] to Phase 1 and records the coverage baseline run as a non-blocking deviation under `FEATURE/evidence/other/`.
- Gate ordering (revision 0.3): the lint-scope task is [P1-T4], before the first phase gate [P1-T5]. Each later Black, Ruff, Pyright, or launcher step runs on a tree where Black and Pyright were clean at baseline and the only baseline Ruff findings (17 UP038 under `.claude/lib/docs/python/`) are out of scope; the launcher runs need `pytest-xdist`, which [P0-T4] installs before [P0-T5]. Task checks of tasks that change no Python file run no format, lint, or type step on Python files.
- `artifacts/orchestration/orchestrator-state.json` stays on disk throughout; only its index entry is removed.
- The installed validator reports a non-blocking G4 warning for the bare `--cov` followed by `--cov-branch` in [P0-T5], [P2-T1], and [P4-T2]. The form is kept because AC-06 and AC-13 state it; pytest-cov does not bind an option-shaped token as the `--cov` value, so the source comes from `[tool.coverage.run]`.
- 2026-12-02 deviation (orchestrator decision, `FEATURE/evidence/other/deviation-logs-directory.2026-12-02T13-19.md`): the first [P0-T5] run failed because the ignored `logs/` directory required by the import-time logging configuration was absent. The orchestrator created `logs/` on this host and [P0-T5] is re-run as a new attempt. [P2-T1] adds a `Create runtime log directory` step (`mkdir -p logs`) before pytest; [P1-T2] and [P3-T6] state the `logs/` precondition. The orchestrator created the `coverage-threshold-increase` and `import-time-logging-configuration` entries, so [P1-T1] Branch B does not stop, [P3-T3] fills the coverage entry, and [P3-T2] also fills the import-time-logging entry.
- No test under `tests/` reads `pyproject.toml`, `pytest.ini`, the workflows, `.gitignore`, `CLAUDE.md`, or the `docs/` files (search of `tests/` for those names returned no file), which is the basis for the "no selected tests" task selections.
