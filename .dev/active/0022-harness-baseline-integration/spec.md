# 2026-12-02-harness-baseline-integration — Spec

- **Issue:** #22
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-02T13-30
- **Status:** Draft
- **Version:** 0.2
- **Research:** `.dev/active/0022-harness-baseline-integration/research/2026-12-02T13-05-harness-baseline-integration-research.md` (authoritative for facts cited below by question number, for example Q1)

## Overview

The orchestration harness was upgraded to version 2.0.2 by push-down (commit `6185eae`), and the repository was cloned to a new host. The repository has not been adapted to the harness, so the harness gates cannot be satisfied by feature work. A survey on 2026-12-02 and the research record found the following gaps:

- The harness resolves `main` as the trunk. The repository default branch is `master`, last updated 2025-09-01. The working trunk was `refactor/typed-data-model`, 86 commits ahead of `master`; pull requests #15 to #21 merged into it. A `main` branch was created from that tip on 2026-12-02, and `origin/main` is at the same commit as `origin/refactor/typed-data-model` (confirmed by the orchestrator).
- `.github/workflows/ci.yml` defines workflow `CI` with one job `lint-test` (Python 3.12, Poetry 2.2.1, `ruff check` without `--no-fix`, `pytest` without coverage) and triggers only on `push` and `pull_request` to `main`. No workflow run exists. The orchestration CI gate (S9), the concurrent-review join, the epic merge gates, and the feature-review cross-check read the workflow name `CI`, the check `CI full run`, and the check `quality-checks7 / Code Quality & Tests (3.13)` with a step named `Enforce Python coverage thresholds`, none of which the workflow produces (research Q1). GitHub Actions is enabled for the repository (confirmed by the orchestrator).
- `.github/workflows/devcontainer-ci.yml` triggers on every pull request to `main`. S9 counts every check on the pull-request head, and its `devcontainer exec` step runs without a prior `devcontainer up`, which is likely to fail (research Q1, unverified until a run exists).
- `AGENTS.md` states that `CLAUDE.md` imports it. No root `CLAUDE.md` exists, so the file that states the coverage thresholds and the policy reading order is absent.
- The test-execution launcher runs the `pytest` suite as `poetry run pytest -n auto` with `-m "not integration and not golden"`. `pytest-xdist` is not declared, the `integration` and `golden` markers are not registered, and the launcher run currently exits 4 (argument error). `pytest.ini` exists and takes precedence over `[tool.pytest.ini_options]` in `pyproject.toml` (research Q3).
- No coverage configuration writes `artifacts/python/lcov.info`, the report the feature-review coverage hook reads (research Q1(d)).
- Black, Ruff, and Pyright are not scoped away from the pushed-down harness trees; Pyright's explicit `exclude` list replaces its default exclusions, so `.claude/` is analyzed, and `diagnosticMode` is a Pylance setting that the CLI does not recognize (research Q4).
- `tests/gui_viewers/test_merge_tab.py` and `quicken_helper/gui_viewers/merge_tab.py` exceed the 800-line hard limit. The file-size hook applies a baseline-free ratchet and blocks only an edit that grows such a file; `config/file-size-baseline.json` is not read by the hook, and adding entries to it is a blocking review finding (research Q5).
- The legacy process documents under `docs/`, `.github/`, and the repository root describe a superseded workflow and reference files that do not exist (research Q7).
- Generated files and orchestration state files are tracked: `.coverage`, `pyright.log`, `pyright_errors.txt`, `gui_errors.txt`, `artifacts/orchestration/orchestrator-state.json`, and `artifacts/test-execution/run-scope.pytest.json` (confirmed tracked by the orchestrator).
- The coverage baseline on this host is unknown. The harness applies line coverage of at least 85% and branch coverage of at least 75% unless the root `CLAUDE.md` states other thresholds.

After the branch was created, the repository owner pushed down the harness TypeScript pack in commit `9550ea3` on this branch. That commit added `.claude/rules/typescript.md`, `.claude/rules/typescript-suppressions.md`, and `.claude/agents/typescript-engineer.md`, updated `.push-down-manifest.json`, and added the push-down record `artifacts/claude-customizations/push-down-20261202T125222Z.json`. That push-down is part of this feature's branch diff.

## Behavior

Adapt the repository so that a feature can pass every harness gate from promotion through merge. The research recommendations are adopted as the design, with the decisions recorded below.

1. **Root `CLAUDE.md`.** Add a root `CLAUDE.md` whose first line is `@AGENTS.md`, followed by these sections:
   - `## Coverage Thresholds`, placed before any other mention of coverage, with one metric per line in the textual form the coverage hook parses (research Q1(e)), for example `- Line coverage >= 85%` and `- Branch coverage >= 75%`. A combined statement such as `line and branch coverage >= 85%` is not used, and the harness defaults are not quoted in comparator form above these lines.
   - `## Compliance Reading Order`: `CLAUDE.md`, `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/rules/python-suppressions.md`, `.claude/rules/powershell.md`, `.claude/rules/tonality.md`, and `.claude/rules/typescript.md` with `.claude/rules/typescript-suppressions.md`, stated as applying when TypeScript files are added. No TypeScript source file exists in the repository at the time of this feature.
   - `## Architecture`: packages `controllers`, `data_model` (`interfaces`, `q_wrapper`, `qif_parsers_emitters`, `excel`), `gui_viewers`, `legacy`, and `utilities`, with tests mirrored under `tests/`.
   - `## Toolchain`: the Black, Ruff, Pyright, and pytest commands, the launcher form `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest`, and the coverage report locations.
   - `## Trunk and CI`: `main` is the trunk; pull requests target `main`; the CI check names `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`, and the step name `Enforce Python coverage thresholds`.
   - `## Repository Hygiene`: `artifacts/` is untracked except `artifacts/claude-customizations/`; paths listed in `.push-down-manifest.json` are not edited by hand.
2. **Coverage thresholds.** The thresholds follow the research Q9 decision rule. When the measured `Phase 0 baseline` line and branch figures meet 85% and 75%, `CLAUDE.md` states 85% and 75%. Otherwise, for each metric below its default, `CLAUDE.md` states the measured figure rounded down to an integer, labels it as an interim threshold, and cites the baseline evidence artifact; a metric that meets its default states the default. The CI step `Enforce Python coverage thresholds` uses the same figures. Thresholds are never met by excluding production files from measurement.
3. **CI workflow.** Rewrite `.github/workflows/ci.yml` to the three-job shape of research Q1:
   - Workflow name `CI`; triggers `push` to `main`, `pull_request` to `main` and `epic/**`, and `workflow_dispatch`; `permissions: contents: read`.
   - Job `quality-checks` named `quality-checks7 / Code Quality & Tests (3.13)`: Python 3.13, Poetry 2.5.1, dependency install with the `dev` and `lint` groups, `black --check .`, `ruff check --no-fix`, `pyright`, `pytest -n auto -m "not integration and not golden"` with `--cov --cov-branch` writing `coverage.xml`, `artifacts/python/coverage.json`, and `artifacts/python/lcov.info`, a step named `Enforce Python coverage thresholds` that reads the totals of `artifacts/python/coverage.json` and fails when line or branch coverage is below the thresholds stated in `CLAUDE.md`, and an `if: always()` upload of the coverage reports.
   - Job named `CI full run` that needs the quality job.
   - Job named `CI Required Gate` that needs both jobs, runs with `if: always()`, and fails unless every needed job succeeded.
   - No Codecov step and no secret reference.
   This is the minimal change. A broader CI restructuring modelled on another repository is a separate later feature.
4. **Dev Container CI.** Restrict `.github/workflows/devcontainer-ci.yml` triggers to `workflow_dispatch` and `pull_request` with `paths: [".devcontainer/**"]`, so it reports no check on a pull request that does not change `.devcontainer/`.
5. **CI data file.** `.github/drm-copilot/ci-required-checks.json` is not authored. It is push-down-owned, its schema is not defined in this repository, and no local consumer reads it (research Q1(c)).
6. **Pytest and coverage configuration.** Add `pytest-xdist` to `[tool.poetry.group.dev.dependencies]` and update `poetry.lock` through Poetry. Move pytest configuration from `pytest.ini` into `[tool.pytest.ini_options]` in `pyproject.toml` (`testpaths = ["tests"]`, the `integration` and `golden` markers, and `addopts` with `--cov-report=lcov:artifacts/python/lcov.info` and `--cov-report=json:artifacts/python/coverage.json`; `-n auto` is not placed in `addopts`), and delete `pytest.ini`. Add `[tool.coverage.run]` with `source = ["quicken_helper"]`, `branch = true`, and `relative_files = true`. No `omit` or `exclude` entry names a production path.
7. **Lint scope.** In `pyproject.toml`: `[tool.black] extend-exclude = '^/(\.claude|\.agents|\.codex|artifacts)/'`; `[tool.ruff] extend-exclude = [".claude", ".agents", ".codex", "artifacts"]` and `force-exclude = true` (`fix = true` is retained for local use); `[tool.pyright]` without `diagnosticMode`, with `exclude` extended by `.claude`, `.agents`, `.codex`, `artifacts`, and `.dev`. These exclusions also cover the files added by commit `9550ea3`.
8. **File size.** `config/file-size-baseline.json` is not authored (research Q5). No covered file in the branch diff, including the files added by commit `9550ea3`, exceeds 800 logical lines. `tests/gui_viewers/test_merge_tab.py` and `quicken_helper/gui_viewers/merge_tab.py` are not modified.
9. **Repository hygiene.** Append repository-owned lines after `# END drm-copilot managed ignores` in `.gitignore`: `/artifacts/*`, `!/artifacts/claude-customizations/`, `/.claude/worktrees/`, `/.coverage`, `/.coverage.*`, `/coverage.xml`, `/htmlcov/`, `/.pytest_cache/`, `/pyright.log`, `/pyright_errors.txt`, and `/gui_errors.txt`. Untrack with `git rm --cached`: `.coverage`, `pyright.log`, `pyright_errors.txt`, `gui_errors.txt`, `artifacts/orchestration/orchestrator-state.json`, and `artifacts/test-execution/run-scope.pytest.json`. The push-down records `artifacts/claude-customizations/push-down-20261202T122632Z.json` and `artifacts/claude-customizations/push-down-20261202T125222Z.json` stay tracked. `.dev/` feature folders stay tracked.
10. **Legacy documents.** Apply the research Q7 dispositions:
    - Archive under `docs/archive/` with an `.archive.md` name: `docs/agent-f-work.agent.md`, `docs/agent-g-work.agent.md`, `docs/agent-h-work.agent.md`, `docs/agent-i-work.agent.md`, `docs/UNIT_TEST_POLICY_VIOLATIONS.md`, `docs/unit-test-policy.md`, `docs/code-change.instructions.md`, `.github/code-change.instructions.md`, `.github/copilot-instructions.md`, `docs/code-review.md`, and `docs/code-remediation-phase-5-12.md`. Two files with the same base name (`code-change.instructions.md`) receive distinct archive names.
    - Move `AGENT_C_SUMMARY.md` to `docs/archive/agent-c-summary.archive.md`.
    - Update `docs/README.md` in place: Python 3.12 or later, Poetry install, the launcher test command, links to `CLAUDE.md` and `.claude/rules/`, and no reference to a missing file.
    - Update `docs/developer-tooling.md` in place: the launcher command, the coverage report paths, the `CLAUDE.md` reference, and removal of the `pytest.ini`, `docs/unit-test-policy.md`, and "tests are currently excluded" statements.
    - Keep `.pre-commit-config.yaml`, `.vscode/tasks.json`, and the existing `docs/archive/` files unchanged.
    - `docs/UNIT_TEST_POLICY_VIOLATIONS.md` and `docs/code-remediation-phase-5-12.md` are archived only after the corresponding `.dev/potential/` entries exist.
11. **Potential entries.** Create `.dev/potential/` entries through the MCP tool `new_potential_entry` (the script route is blocked by `.claude/hooks/enforce-promotion-mcp-only.ps1`):
    - Unit-test policy `tmp_path` removal. Scope: the non-GUI test files that research Q7 lists as using `tmp_path`, namely `tests/controllers/test_qif_loader_protocol.py`, `tests/legacy/test_qdx_probe.py`, `tests/legacy/test_qfx_to_txn.py`, `tests/legacy/test_qif_to_csv_unit.py`, `tests/legacy/test_qif_writer.py`, and `tests/legacy/test_qif_writer_extra.py`. The entry records that `tests/gui_viewers/test_merge_tab.py` is deferred because the owner has decided to replace the Tk interface, and that the file must end at 800 lines or fewer when it is next modified.
    - Phase 12.1 cross-reference registry.
    - Phase 12.2 background tasks and progress hooks.
    - Phase 12.3 configurable pipelines.
    - Coverage threshold increase, created only when an interim threshold is recorded under item 2.
    - Missing `scripts/` validators: `scripts/dev_tools/validate_orchestration_artifacts.py` and `scripts/powershell/PoshQC/PoshQC.psd1` are absent, so the branch-current plan validator and the `pester` launcher suite are unavailable (research `## Additional Findings`).
12. **Trunk.** `main` is the trunk and the pull-request base. `master` and `refactor/typed-data-model` are not changed. The GitHub default-branch setting, branch rulesets, and secrets are owner settings and out of scope.
13. **Push-down content.** The branch diff contains the TypeScript pack push-down from commit `9550ea3`. The change to `.push-down-manifest.json` in the branch diff is backed by the tracked push-down record `artifacts/claude-customizations/push-down-20261202T125222Z.json`. No pushed-down file, including `AGENTS.md`, is edited by hand.

## Inputs / Outputs

- Inputs (CLI flags, files, env vars):
  - Existing `pyproject.toml`, `poetry.lock`, `pytest.ini`, `.gitignore`, `.github/workflows/ci.yml`, `.github/workflows/devcontainer-ci.yml`, and the legacy documents listed under Behavior item 10.
  - The `Phase 0 baseline` coverage report `artifacts/python/coverage.json` (source of the threshold figures).
  - `env -u VIRTUAL_ENV` for Poetry commands that modify the lock file, as required by `.claude/hooks/enforce-worktree-poetry-venv.ps1`.
- Outputs (artifacts, logs, telemetry):
  - Root `CLAUDE.md`.
  - Coverage reports `artifacts/python/lcov.info` and `artifacts/python/coverage.json` (untracked), and `coverage.xml` in CI.
  - CI checks `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate` from workflow `CI`; CI artifact `python-coverage`.
  - Feature evidence under `.dev/active/0022-harness-baseline-integration/evidence/<kind>/`, including baseline and final coverage figures.
  - `.dev/potential/` entries listed under Behavior item 11.
- Config keys and defaults:
  - `[tool.pytest.ini_options]`: `testpaths`, `markers`, `addopts`.
  - `[tool.coverage.run]`: `source`, `branch`, `relative_files`.
  - `[tool.black] extend-exclude`; `[tool.ruff] extend-exclude`, `force-exclude`, `fix = true` (unchanged); `[tool.pyright] exclude`, `diagnosticMode` removed.
  - `config/test-execution-policy.json` and `config/test-cadence.json` stay absent; the launcher defaults apply and every suite resolves `CURRENT` (research Q3).
- Versioning or backward-compatibility constraints:
  - `requires-python = ">=3.12"` is unchanged; CI runs Python 3.13.
  - The CI Poetry pin is 2.5.1, matching the local Poetry version used to regenerate `poetry.lock`.
  - Ordinary `pytest` runs without `--cov`, including the VS Code Test Explorer, are unaffected by the `--cov-report` options in `addopts`.

## API / CLI Surface

No product command-line or API surface changes. The developer command surface after this feature:

- Example invocations with expected outputs (concise):
  - `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` — exit 0.
  - `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing` — exit 0; writes `artifacts/python/lcov.info` and `artifacts/python/coverage.json`.
  - `poetry run black --check .` — exit 0.
  - `poetry run ruff check --no-fix` — exit 0.
  - `poetry run pyright` — exit 0, 0 errors.
  - `gh workflow run CI --ref <branch>` — starts workflow `CI` through `workflow_dispatch`.
- Contracts and validation rules:
  - Workflow name `CI`, job names `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`, and step name `Enforce Python coverage thresholds` are read by name by harness gates and must match exactly.
  - Coverage threshold lines in `CLAUDE.md` must be parseable by `Get-FeatureReviewCoverageThreshold` in `.claude/hooks/feature-review-coverage-thresholds.ps1`: one metric per line, the metric name followed by `>=` (or another accepted comparator) and `NN%`; the first match in file order governs.

## Data & State

- Data transformations and invariants:
  - No product data model, file format, or runtime state changes.
  - Invariant: the thresholds in `CLAUDE.md` and in the CI step `Enforce Python coverage thresholds` are the same figures.
  - Invariant: every production source file under `quicken_helper/` remains in the coverage denominator.
- Caching or persistence details:
  - CI caches `.venv` keyed on the Python version and `poetry.lock`.
  - Generated outputs under `artifacts/` and the root coverage and Pyright outputs become ignored; only `artifacts/claude-customizations/` remains tracked under `artifacts/`.
- Migration or backfill requirements (if any):
  - `git rm --cached` for the six tracked generated or state files listed under Behavior item 9; the files remain on disk.
  - Legacy documents move with `git mv` to preserve history.

## Constraints & Risks

- No production Python module changes behavior, and no test module changes. The change set is configuration, workflow, documentation, and repository hygiene.
- No path listed in `.push-down-manifest.json` is changed by this feature's own commits; an edit would be reported as a manifest hash mismatch. Only the owner's push-down commit `9550ea3` changes the manifest, backed by its push-down record.
- No production file may be excluded from coverage measurement. If measured coverage is below the default thresholds, the interim threshold is stated explicitly in `CLAUDE.md`; it is not met by exclusion.
- A workflow change needs a green run on the branch head before merge (`.claude/rules/ci-workflows.md`).
- The suite has not run on Linux in CI, and `pytest -n auto` runs it in parallel for the first time. Risks: tkinter availability, case-sensitive paths, CRLF line-ending tests in `tests/legacy/`, and shared module state across workers. A failure caused only by parallel or CI execution is handled through the remediation loop; worker count is not reduced (the launcher refuses `-n` counts and `-p no:xdist`).
- Whether coverage.py creates `artifacts/python/` for the report outputs is not verified; the first launcher run with `--cov` confirms it.
- The coverage.py JSON field names used by the threshold step (`totals.covered_lines`, `num_statements`, `covered_branches`, `num_branches`) come from coverage.py documentation and are verified by the first CI run.
- The `pr-base-branch-merge-base` tie between `main` and `refactor/typed-data-model` resolves to `main` only while `refactor/typed-data-model` receives no new commits.
- `scripts/dev_tools/validate_orchestration_artifacts.py` is absent, so plan and checkpoint validation uses the installed MCP validator only.
- The GitHub default-branch setting, branch rulesets, and secrets are owner settings and are out of scope.

## Implementation Strategy

- Implementation scope (what changes, not sequencing):
  - Added: `CLAUDE.md`.
  - Modified: `pyproject.toml`, `poetry.lock`, `.gitignore`, `.github/workflows/ci.yml`, `.github/workflows/devcontainer-ci.yml`, `docs/README.md`, `docs/developer-tooling.md`.
  - Deleted: `pytest.ini`.
  - Moved to `docs/archive/`: the documents listed under Behavior item 10.
  - Untracked: the six files listed under Behavior item 9.
  - Added by `new_potential_entry`: the `.dev/potential/` entries listed under Behavior item 11.
  - Unchanged: `quicken_helper/`, `tests/`, every path in `.push-down-manifest.json`, `master`, and `refactor/typed-data-model`.
- New classes/functions/commands to add or update: none in product code. The CI step `Enforce Python coverage thresholds` is an inline workflow script without a `pwsh` shell.
- Dependency changes (new/removed packages) and rationale: add `pytest-xdist` to the `dev` group, required by the launcher's `-n auto` invocation. No other dependency changes.
- Logging/telemetry additions and locations: none. CI uploads the coverage reports as artifact `python-coverage` with `if: always()` for diagnosis.
- Rollout plan (feature flags, staged deploys, fallback path):
  - Phase 0 records static baselines, the failing launcher run (exit 4) as fail-before evidence, the test-infrastructure prerequisite change, and the `Phase 0 baseline` coverage run (research Q9). If the plan validator rejects a tracked-file change in Phase 0, Phase 1 performs the prerequisite change and records the coverage baseline run as a non-blocking deviation under `evidence/other/`.
  - The `CLAUDE.md` thresholds and the CI step thresholds are written after the baseline figures exist.
  - The workflow change is verified by a green `CI` run on the pull-request head.

## Acceptance Criteria

Criteria marked **[CI-dependent]** require the result of CI on the pull-request head and are checked off at S9. `<base>` denotes `origin/main`.

- [x] AC-01: A root `CLAUDE.md` exists and its first line is exactly `@AGENTS.md`.
- [x] AC-02: `CLAUDE.md` contains a `## Coverage Thresholds` section with one line in the form `Line coverage >= NN%` and a separate line in the form `Branch coverage >= NN%`; no comparator-form coverage statement appears earlier in the file; and `Get-FeatureReviewCoverageThreshold` in `.claude/hooks/feature-review-coverage-thresholds.ps1`, run against the root `CLAUDE.md`, returns the line and branch figures stated on those lines.
- [x] AC-03: The thresholds stated in `CLAUDE.md` satisfy the Q9 decision rule against the `Phase 0 baseline` evidence: each metric states the default (85% line, 75% branch) when the measured figure meets it, and otherwise states the measured figure rounded down, labeled interim, with the evidence artifact path cited.
- [x] AC-04: `CLAUDE.md` contains a `## Compliance Reading Order` section listing, in order, `CLAUDE.md`, `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/rules/python-suppressions.md`, `.claude/rules/powershell.md`, and `.claude/rules/tonality.md`, and listing `.claude/rules/typescript.md` and `.claude/rules/typescript-suppressions.md` as applying when TypeScript files are added.
- [x] AC-05: `CLAUDE.md` contains `## Architecture`, `## Toolchain`, `## Trunk and CI`, and `## Repository Hygiene` sections; `## Toolchain` contains the command `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest`; `## Trunk and CI` states that `main` is the trunk and names `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`, and `Enforce Python coverage thresholds`.
- [x] AC-06: `.github/workflows/ci.yml` declares `name: CI`; triggers `push` to `main`, `pull_request` to `main` and `epic/**`, and `workflow_dispatch`; a job named `quality-checks7 / Code Quality & Tests (3.13)` on Python 3.13 and Poetry 2.5.1 that runs `black --check .`, `ruff check --no-fix`, `pyright`, `pytest -n auto` with `--cov --cov-branch` writing `artifacts/python/coverage.json` and `artifacts/python/lcov.info`, and a step named `Enforce Python coverage thresholds` using the figures stated in `CLAUDE.md`; a job named `CI full run` that needs the quality job; and a job named `CI Required Gate` with `if: always()` that needs both jobs. The file contains no `codecov` reference and no `secrets.` reference.
- [x] AC-07: `.github/workflows/devcontainer-ci.yml` triggers only on `workflow_dispatch` and on `pull_request` restricted by `paths` to `.devcontainer/**`.
- [ ] AC-08: [CI-dependent] On the pull-request head into `main`, workflow `CI` completes with conclusion `success` for event `pull_request`; `gh pr checks` reports `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate` in bucket `pass`; and no check on the head is in bucket `fail`, `cancel`, or `pending`.
- [ ] AC-09: [CI-dependent] In that `CI` run, the step `Enforce Python coverage thresholds` concludes `success`.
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
- [ ] AC-25: The `validate_push_down_integration` verdict is `pass` on the final branch head.
- [ ] AC-26: The pull request targets base `main`, and the commits of `origin/master` and `origin/refactor/typed-data-model` at merge time equal the commits recorded in the Phase 0 evidence.

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests or demos
- [ ] Behavior matches acceptance criteria in all documented environments
- [ ] Tests updated/added (unit/integration as applicable)
- [ ] Edge cases and error handling covered by tests
- [ ] Docs updated (README, .dev/active/... links)
- [ ] Telemetry/logging added or updated (if applicable)
- [ ] Toolchain pass completed (format → lint → type-check → test)

Notes: no test module changes in this feature (non-goal); the "Tests updated/added" and "Edge cases" items are satisfied by the launcher run (AC-12, AC-13) and the CI run (AC-08, AC-09). No telemetry changes.

## Seeded Test Conditions (from potential)
- [ ] Full pytest suite through the launcher, with coverage, on this host
- [ ] CI run on the pull-request head
- [ ] `validate_push_down_integration` verdict remains `pass`
