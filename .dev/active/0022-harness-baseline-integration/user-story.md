# `2026-12-02-harness-baseline-integration` — User Story

- Issue: #22
- Owner: repository owner
- Status: Draft
- Last Updated: 2026-12-02T13-30

## Story Statement

- As the repository owner, I want the repository configured to meet the harness 2.0.2 gates (root `CLAUDE.md`, a `CI` workflow with the checks the gates read, a working test-execution launcher, and recorded coverage thresholds), so that later features can pass every gate from promotion through merge without per-feature workarounds.
- As an orchestrated agent working in this repository, I want one root policy file, a single test command that works on this host, and CI check names that match the harness, so that I can verify my work against the same gates the reviewer and the merge gate apply.
- As a reviewer, I want the superseded process documents archived, the open work recorded as `.dev/potential/` entries, and generated files removed from version control, so that the repository contains one current source for each policy and status record.

## Problem / Why

The orchestration harness was upgraded to version 2.0.2 by push-down (commit `6185eae`), and the repository was cloned to a new host. The repository has not been adapted to the harness, so the harness gates cannot be satisfied by feature work. A survey on 2026-12-02 and the research record (`.dev/active/0022-harness-baseline-integration/research/2026-12-02T13-05-harness-baseline-integration-research.md`) found the following gaps:

- The harness resolves `main` as the trunk. The repository default branch is `master`, last updated 2025-09-01. The working trunk was `refactor/typed-data-model`; a `main` branch was created from its tip on 2026-12-02, and `origin/main` is at the same commit.
- `.github/workflows/ci.yml` does not produce the workflow and check names the harness gates read (`quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`, step `Enforce Python coverage thresholds`), has no `workflow_dispatch` or `epic/**` trigger, and no workflow run exists. `.github/workflows/devcontainer-ci.yml` runs on every pull request to `main` and is likely to fail.
- No root `CLAUDE.md` exists, so the coverage thresholds and the policy reading order are not stated.
- The test-execution launcher exits 4 because `pytest-xdist` is not declared and the `integration` and `golden` markers are not registered; `pytest.ini` overrides any pytest configuration in `pyproject.toml`, and no configuration writes the LCOV report the review coverage hook reads.
- Black, Ruff, and Pyright are not scoped away from the pushed-down harness trees.
- `tests/gui_viewers/test_merge_tab.py` and `quicken_helper/gui_viewers/merge_tab.py` exceed the 800-line hard limit. A `config/file-size-baseline.json` entry for them would be a blocking review finding, so the files are left unmodified instead.
- The legacy process documents describe a superseded workflow and reference missing files.
- Generated and orchestration state files are tracked: `.coverage`, `pyright.log`, `pyright_errors.txt`, `gui_errors.txt`, `artifacts/orchestration/orchestrator-state.json`, and `artifacts/test-execution/run-scope.pytest.json`.
- The coverage baseline on this host is unknown.

After the branch was created, the repository owner pushed down the harness TypeScript pack in commit `9550ea3` on this branch (`.claude/rules/typescript.md`, `.claude/rules/typescript-suppressions.md`, `.claude/agents/typescript-engineer.md`, an updated `.push-down-manifest.json`, and the push-down record `artifacts/claude-customizations/push-down-20261202T125222Z.json`). That push-down is part of this feature's branch diff.

## Personas & Scenarios

- Persona: Repository owner
  - Who: the maintainer of the Quicken helper codebase who runs the harness and approves merges.
  - Cares about: gates that pass on legitimate work, a single trunk, and a recorded coverage floor that reflects the measured state of the code.
  - Constraints: owner-only settings (default branch, rulesets, secrets) are changed manually and are not part of this feature; pushed-down harness files are owned by push-down and are not edited by hand.
  - Goals and frustrations: feature work is currently blocked by missing repository configuration rather than by defects in the work itself.
  - Context and motivation: the harness upgrade and the move to a new host changed which gates apply.
- Persona: Orchestrated engineering agent
  - Who: a delegated planner, executor, or reviewer agent running in a feature worktree.
  - Cares about: deterministic commands with defined exit codes, a stated coverage threshold, and CI checks whose names match the gate definitions.
  - Constraints: must use the test-execution launcher; may not reduce parallel workers; may not exclude production files from coverage.
  - Goals and frustrations: the launcher exits 4, the review coverage hook finds no LCOV report, and the CI gate reads check names the workflow does not produce.
  - Context and motivation: every later feature depends on these gates.
- Scenario: Owner runs the first feature after the baseline integration
  - Actor: the repository owner, through the orchestrator.
  - Trigger: a new feature is promoted to `.dev/active/`.
  - Steps: the planner reads `CLAUDE.md` for the reading order and thresholds; the executor runs `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` for each task check and the coverage variant for the final QA loop; the pull request targets `main`; workflow `CI` reports `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`; the reviewer compares its `## CI Cross-check` rows with those checks.
  - Obstacles or decisions: if measured coverage is below 85% line or 75% branch, the interim threshold in `CLAUDE.md` governs, and a `.dev/potential/` entry records raising it.
  - Expected outcome: the feature passes S9, the concurrent-review join, and the merge gate without repository-level remediation.
- Scenario: Owner resumes the unit-test policy work
  - Actor: the repository owner.
  - Trigger: the owner selects the `tmp_path` removal entry from `.dev/potential/`.
  - Steps: the entry is promoted; its scope is the non-GUI test files; `tests/gui_viewers/test_merge_tab.py` is excluded because the owner has decided to replace the Tk interface.
  - Obstacles or decisions: any later edit to `test_merge_tab.py` or `merge_tab.py` must bring the file to 800 lines or fewer.
  - Expected outcome: the work proceeds without a file-size baseline entry and without a blocking review finding.

## Acceptance Criteria

Criteria marked **[CI-dependent]** require the result of CI on the pull-request head and are checked off at S9. `<base>` denotes `origin/main`. Behavior item numbers refer to `## Behavior` in `spec.md`.

- [x] AC-01: A root `CLAUDE.md` exists and its first line is exactly `@AGENTS.md`.
- [x] AC-02: `CLAUDE.md` contains a `## Coverage Thresholds` section with one line in the form `Line coverage >= NN%` and a separate line in the form `Branch coverage >= NN%`; no comparator-form coverage statement appears earlier in the file; and `Get-FeatureReviewCoverageThreshold` in `.claude/hooks/feature-review-coverage-thresholds.ps1`, run against the root `CLAUDE.md`, returns the line and branch figures stated on those lines.
- [x] AC-03: The thresholds stated in `CLAUDE.md` satisfy the Q9 decision rule against the `Phase 0 baseline` evidence: each metric states the default (85% line, 75% branch) when the measured figure meets it, and otherwise states the measured figure rounded down, labeled interim, with the evidence artifact path cited.
- [x] AC-04: `CLAUDE.md` contains a `## Compliance Reading Order` section listing, in order, `CLAUDE.md`, `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/rules/python-suppressions.md`, `.claude/rules/powershell.md`, and `.claude/rules/tonality.md`, and listing `.claude/rules/typescript.md` and `.claude/rules/typescript-suppressions.md` as applying when TypeScript files are added.
- [x] AC-05: `CLAUDE.md` contains `## Architecture`, `## Toolchain`, `## Trunk and CI`, and `## Repository Hygiene` sections; `## Toolchain` contains the command `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest`; `## Trunk and CI` states that `main` is the trunk and names `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`, and `Enforce Python coverage thresholds`.
- [x] AC-06: `.github/workflows/ci.yml` declares `name: CI`; triggers `push` to `main`, `pull_request` to `main` and `epic/**`, and `workflow_dispatch`; a job named `quality-checks7 / Code Quality & Tests (3.13)` on Python 3.13 and Poetry 2.5.1 that runs `black --check .`, `ruff check --no-fix`, `pyright`, `pytest -n auto` with `--cov --cov-branch` writing `artifacts/python/coverage.json` and `artifacts/python/lcov.info`, and a step named `Enforce Python coverage thresholds` using the figures stated in `CLAUDE.md`; a job named `CI full run` that needs the quality job; and a job named `CI Required Gate` with `if: always()` that needs both jobs. The file contains no `codecov` reference and no `secrets.` reference.
- [x] AC-07: `.github/workflows/devcontainer-ci.yml` triggers only on `workflow_dispatch` and on `pull_request` restricted by `paths` to `.devcontainer/**`.
- [x] AC-08: [CI-dependent] On the pull-request head into `main`, workflow `CI` completes with conclusion `success` for event `pull_request`; `gh pr checks` reports `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate` in bucket `pass`; and no check on the head is in bucket `fail`, `cancel`, or `pending`.
- [x] AC-09: [CI-dependent] In that `CI` run, the step `Enforce Python coverage thresholds` concludes `success`.
- [x] AC-10: `pyproject.toml` declares `pytest-xdist` under `[tool.poetry.group.dev.dependencies]`, `poetry.lock` contains a `pytest-xdist` package entry, and `env -u VIRTUAL_ENV poetry check --lock` exits 0.
- [x] AC-11: `pytest.ini` does not exist; `pyproject.toml` contains `[tool.pytest.ini_options]` with `testpaths = ["tests"]`, registered `integration` and `golden` markers, and `addopts` containing `--cov-report=lcov:artifacts/python/lcov.info` and `--cov-report=json:artifacts/python/coverage.json` and not containing `-n`; and `[tool.coverage.run]` with `source = ["quicken_helper"]`, `branch = true`, and `relative_files = true`. No coverage `omit` or `exclude` entry names a path under `quicken_helper/`.
- [x] AC-12: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` exits 0.
- [x] AC-13: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing` exits 0 and writes `artifacts/python/lcov.info` and `artifacts/python/coverage.json`; the numeric line and branch coverage of the `Phase 0 baseline` run and of the final QA run are recorded in feature evidence under `evidence/<kind>/`; and the final figures are at or above the thresholds stated in `CLAUDE.md`.
- [x] AC-14: `poetry run black --check .`, `poetry run ruff check --no-fix`, and `poetry run pyright` each exit 0, and Pyright reports 0 errors.
- [x] AC-15: `pyproject.toml` contains `[tool.black] extend-exclude` matching `.claude`, `.agents`, `.codex`, and `artifacts`; `[tool.ruff] extend-exclude` listing `.claude`, `.agents`, `.codex`, and `artifacts` with `force-exclude = true`; and `[tool.pyright] exclude` containing `.claude`, `.agents`, `.codex`, `artifacts`, and `.dev`, with no `diagnosticMode` key.
- [x] AC-16: No covered file (extensions `.py .ps1 .psm1 .ts .tsx .js .cjs .mjs .cs .sh .bats`) added or modified in `git diff --name-only <base>...HEAD`, including the files added by commit `9550ea3`, has more than 800 logical lines; `git diff --name-only <base>...HEAD -- tests/gui_viewers/test_merge_tab.py quicken_helper/gui_viewers/merge_tab.py` prints nothing; and `config/file-size-baseline.json` does not exist.
- [x] AC-17: `.github/drm-copilot/ci-required-checks.json` does not exist.
- [x] AC-18: Each document assigned to archiving under Behavior item 10 is absent from its original path and present under `docs/archive/` with an `.archive.md` name, and `AGENT_C_SUMMARY.md` is present as `docs/archive/agent-c-summary.archive.md`.
- [x] AC-19: `docs/README.md` and `docs/developer-tooling.md` reference `CLAUDE.md` and the launcher command, and contain no reference to `pytest.ini`, `docs/unit-test-policy.md`, `pip install -e .`, or Python 3.10.
- [x] AC-20: Every relative link target in a Markdown file under `docs/` (excluding `docs/archive/`), under `.github/`, or at the repository root resolves to an existing file.
- [x] AC-21: `.dev/potential/` contains entries created through `new_potential_entry` for: unit-test policy `tmp_path` removal (recording that `tests/gui_viewers/test_merge_tab.py` is deferred because the owner has decided to replace the Tk interface); Phase 12.1 cross-reference registry; Phase 12.2 background tasks and progress hooks; Phase 12.3 configurable pipelines; the missing `scripts/` validators; and, only when `CLAUDE.md` states an interim threshold, a coverage threshold increase.
- [x] AC-22: `.gitignore` contains the lines listed under Behavior item 9 after the `# END drm-copilot managed ignores` line, and the managed block is unchanged; `git ls-files` prints nothing for `.coverage`, `pyright.log`, `pyright_errors.txt`, `gui_errors.txt`, `artifacts/orchestration/orchestrator-state.json`, and `artifacts/test-execution/run-scope.pytest.json`; `git check-ignore` exits 0 for each of those paths; every path printed by `git ls-files artifacts` is under `artifacts/claude-customizations/`; and `artifacts/claude-customizations/push-down-20261202T122632Z.json` and `artifacts/claude-customizations/push-down-20261202T125222Z.json` are tracked.
- [x] AC-23: `git diff --name-only <base>...HEAD -- quicken_helper tests` prints nothing.
- [x] AC-24: `git diff --name-only 9550ea3 HEAD` prints no path that is listed in `.push-down-manifest.json` and does not print `.push-down-manifest.json`; the TypeScript pack files `.claude/rules/typescript.md`, `.claude/rules/typescript-suppressions.md`, and `.claude/agents/typescript-engineer.md` are present in `git diff --name-only <base>...HEAD`; and `artifacts/claude-customizations/push-down-20261202T125222Z.json` is tracked.
- [x] AC-25: The `validate_push_down_integration` verdict is `pass` on the final branch head.
- [ ] AC-26: The pull request targets base `main`, and the commits of `origin/master` and `origin/refactor/typed-data-model` at merge time equal the commits recorded in the Phase 0 evidence.

## Non-Goals

- No production Python module under `quicken_helper/` changes behavior, and no file under `quicken_helper/` or `tests/` is modified.
- No path listed in `.push-down-manifest.json` is changed by this feature's own commits; the TypeScript pack push-down in commit `9550ea3` is the owner's push-down, not a hand edit.
- `config/file-size-baseline.json` is not authored, and `tests/gui_viewers/test_merge_tab.py` and `quicken_helper/gui_viewers/merge_tab.py` are not split or edited.
- `.github/drm-copilot/ci-required-checks.json` is not authored.
- No broader CI restructuring modelled on another repository; that is a separate later feature.
- No Codecov integration and no repository secrets.
- `config/test-execution-policy.json` and `config/test-cadence.json` are not added.
- The GitHub default-branch setting, branch rulesets, and secrets are not changed; `master` and `refactor/typed-data-model` are not changed.
- The `tmp_path` removal, Phase 12.1 to 12.3 work, the missing `scripts/` validators, and any coverage threshold increase are recorded as `.dev/potential/` entries and are not implemented here.
