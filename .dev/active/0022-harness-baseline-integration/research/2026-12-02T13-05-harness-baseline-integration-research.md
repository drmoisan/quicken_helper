# Harness Baseline Integration (Issue #22) — Research

- Issue: #22
- Feature folder: `.dev/active/0022-harness-baseline-integration`
- Scope: verified facts for the spec author and planner. Facts that need `git` or `gh` are marked "orchestrator to confirm".
- Harness version read: 2.0.2 (`.push-down-manifest.json` key `payload_version`).

## Summary of Recommendations

1. Rewrite `.github/workflows/ci.yml` as workflow `CI` with three jobs: a quality job that runs Black, Ruff (`--no-fix`), Pyright, `pytest -n auto` with coverage, and a step named `Enforce Python coverage thresholds`; a job named `CI full run`; and a job named `CI Required Gate`. Add `workflow_dispatch` and `epic/**` triggers.
2. Restrict `.github/workflows/devcontainer-ci.yml` so it does not run on every pull request into `main` (S9 fails on any failing check on the head).
3. Add root `CLAUDE.md` starting with `@AGENTS.md`, with a policy reading order section and a coverage threshold section written in the exact textual form the hook parses.
4. Declare `pytest-xdist`; move pytest configuration from `pytest.ini` into `pyproject.toml` `[tool.pytest.ini_options]` (the skill says markers are registered in `pyproject.toml`, but `pytest.ini` takes precedence while it exists); add `[tool.coverage.*]` so the LCOV report lands at `artifacts/python/lcov.info`.
5. Scope Black, Ruff, and Pyright away from the harness trees; remove `diagnosticMode`.
6. Do not author `config/file-size-baseline.json` in this feature (see Q5; adding entries is a blocking review finding). Revise the draft acceptance criterion accordingly.
7. Ignore `artifacts/*` except `artifacts/claude-customizations/`, plus the stale root files, below the managed block of `.gitignore`.
8. Archive the superseded process documents; record the open work as `.dev/potential/` entries through `mcp__drm-copilot__new_potential_entry`.

## Q1. CI Contract for a Destination Repository

### What each gate reads (verified)

| Consumer | What it reads | Name dependency |
|---|---|---|
| S9 (`## Step S9 — CI Green Gate`, `.claude/skills/orchestrate/SKILL.md`) | `gh pr checks --json bucket,name,state,link,workflow` on the PR head, every check, required or not; parsed by `.claude/lib/ci-gate/Invoke-CiGateParser.ps1` (`Get-CiGateConclusion`) | None for a standalone PR. Any `fail`/`cancel` bucket yields `failure`; any `pending` yields `pending`. "no checks reported" is never green for any PR (stays `pending`). |
| Concurrent join (`## Concurrent Review and CI (review_mode)`, item 5) | A check named `CI full run` with conclusion `success` at the reviewed head (or a feature-folder-only ancestor) | Literal check name `CI full run`. Skill-level, not hook-level (`.claude/rules/orchestrator-state.md`, Concurrent-Review honest disclosure). |
| Standalone merge, green-CI branch (`.claude/hooks/enforce-epic-merge-gate-green-ci.ps1`; rule section "Green-CI standalone merge (issue #997)") | Checkpoint `step9_status`, `ci_gate.conclusion`, `ci_gate.head_sha`, `pr_gate.pr_number`, live head from one `gh pr view` | No check name. |
| Epic child merge (`enforce-epic-merge-gate-child-ci.ps1`, `Get-EpicMergeGateChildCiDecision`) | `gh run list --commit <head>` filtered to `workflowName -cne 'CI'` | Literal workflow name `CI`; event `pull_request` or the recorded `workflow_dispatch`. |
| S9 dispatch fallback (epic child) | `gh workflow run CI --ref <branch>` | Workflow name `CI` and a `workflow_dispatch` trigger. |
| Release merge leg (`enforce-epic-merge-gate-release.ps1`) | Newest `CI` `pull_request` run on head | Workflow name `CI`; inert without `.claude/release-commit-allowance.json` (absent here). |
| Runtime tiers (`.claude/skills/test-execution-policy/scripts/Invoke-TestCadence.ps1`, `refresh`, `baseline`) | `gh run list --workflow CI --branch main --event push`; a job named `CI full run` with `success` | Inert while `config/test-cadence.json` is absent (every suite resolves CURRENT, reason `TIER_CONFIG_MISSING`). |
| Feature review (`.claude/agents/feature-review.md` Coverage section; `.claude/skills/feature-review-workflow/SKILL.md` step 4 and 5) | `## CI Cross-check` rows compared at the join with `gh pr checks` at the live head (orchestrate item 11); Python total from the CI result of a step named `Enforce Python coverage thresholds`; the workflow skill names the row `quality-checks7 / Code Quality & Tests (3.13)` | A row whose check is not reported is a mismatch and becomes a synthetic Blocking finding. |

Answers to the sub-questions:

- (a) `CI full run` is required at the reviewed head under `review_mode: "concurrent"`. This run's checkpoint `artifacts/orchestration/orchestrator-state.json` records `review_mode: "concurrent"` (verified), and `.claude/hooks/enforce-epic-merge-gate-review.ps1` exists, so new runs default to concurrent (orchestrate item 1). In the source repository the check is produced by job id `full-run-marker` with `name: CI full run` (execution-environment brief, `## CI Shape and Required Checks`). A top-level job's check name is its `name:` value.
- (b) `CI Required Gate` is not read by any hook, parser, or skill script in this repository (searched `.claude/**/*.ps1` for `CI Required Gate`: no match). It is named only in prose (brief "Destination CI data (#1050)"; orchestrator-state rule "the required `CI Required Gate` context is the control there", which refers to a ruleset). It is not required for this feature; adding it is recommended so a later ruleset can require one context.
- (c) `.github/drm-copilot/ci-required-checks.json`: no file in this repository reads it (searched the whole tree; only the two `execution-environment` SKILL copies mention it). The brief states only that it names the workflow (`CI`) and its single required context (`CI Required Gate`). Its exact schema is defined in the installed extension's push-down code, not in this tree: unverified. The `push-down-integration` skill uses it for kind `missing-required-check` ("No job in the data file's workflow produces a required check"). This destination's push-down selected only Claude packs `core`, `powershell`, `python` and wrote no `.github/` file (`.push-down-manifest.json` has no `.github/` key). Recommendation: do not hand-author the file; it is push-down-owned when CI is pushed down. The orchestrator may call `mcp__drm-copilot__detect_push_down_integration` to confirm that no item references it.
- (d) Python coverage report read by the review coverage hook: `artifacts/python/lcov.info` (LCOV), not `coverage.json` or `coverage.xml`. Sources: `Get-LanguageRepoCoverage` and `Get-LanguageBranchCoverage` in `.claude/hooks/validate-feature-review-coverage-metrics.ps1` (sums `LF`/`LH` and `BRF`/`BRH`), and `Get-FeatureReviewCoverageReportPath` in `.claude/hooks/validate-feature-review-coverage-freshness.ps1`. Freshness (`Get-FeatureReviewCoverageFreshnessDecision`): applies only when the review's item root differs from the session root; the report is stale when its last-write time is earlier than the committer time of `git log -1 --format=%ct HEAD -- *.py` in the item worktree; `artifacts/pr_context.summary.txt` must also exist there. Run scope: a report written inside a `selection` record `artifacts/test-execution/run-scope.pytest.json` window is per-file evidence and no repository-wide floor applies (`Get-FeatureReviewCoverageReportScope`). The coverage check fires only when `artifacts/pr_context.summary.txt` lists a changed `.py` file (`Get-ChangedLanguageSet`); `pyproject.toml`, YAML, and Markdown changes do not trigger it.
- (e) Thresholds come from the root `CLAUDE.md` through `Get-FeatureReviewCoverageThreshold` in `.claude/hooks/feature-review-coverage-thresholds.ps1`. Required textual form, per metric, on one line: `line coverage` or `branch coverage` followed (no `%` in between) by `>=`, `≥`, `at least`, `minimum`, `minimum of`, or `no less than` and then `NN%`; or `NN%` followed by `minimum`, `at least`, `or more`, `or higher`, `or above`, `or greater`. The first match in file order wins. A combined statement (`line and branch coverage >= 85%`) matches neither metric. An unreadable `CLAUDE.md` fails closed; an absent one uses 85/75.

### CI workflow rule (`.claude/rules/ci-workflows.md`)

- A `pwsh` step that deliberately runs a failing command must reset `$LASTEXITCODE` or end with `exit 0`. The proposed workflow has no `pwsh` step.
- A repository that uses `epic/<slug>-integration` branches must list `epic/**` in the `pull_request` branches of the workflow named `CI`.
- `modified-workflow-needs-green-run`: a workflow change needs a green run on the branch head before merge.

### Minimal change to `.github/workflows/ci.yml`

Current state (verified): workflow `CI`, one job `lint-test`, triggers `push` and `pull_request` on `main`, Python 3.12, Poetry 2.2.1, `ruff check` without `--no-fix`, `pytest` without coverage. No workflow run exists (issue survey; orchestrator to confirm GitHub Actions is enabled for the repository).

Proposed shape (all names are load-bearing):

```yaml
name: CI
on:
  push:
    branches: [main]
  pull_request:
    branches: [main, "epic/**"]
  workflow_dispatch:
permissions:
  contents: read
jobs:
  quality-checks:
    name: quality-checks7 / Code Quality & Tests (3.13)
    runs-on: ubuntu-latest
    steps:
      # checkout, setup-python 3.13, install Poetry, cache .venv (key includes python version and poetry.lock)
      - name: Install dependencies
        run: poetry install --with dev,lint --no-interaction
      - name: Check formatting (Black)
        run: poetry run black --check .
      - name: Lint (Ruff)
        run: poetry run ruff check --no-fix
      - name: Type check (Pyright)
        run: poetry run pyright
      - name: Run tests with Pytest
        run: >-
          poetry run pytest -n auto -m "not integration and not golden"
          --cov --cov-branch --cov-report=term-missing
          --cov-report=xml:coverage.xml
          --cov-report=json:artifacts/python/coverage.json
          --cov-report=lcov:artifacts/python/lcov.info
      - name: Enforce Python coverage thresholds
        # reads totals of artifacts/python/coverage.json; fails when
        # covered_lines/num_statements or covered_branches/num_branches
        # is below the thresholds stated in CLAUDE.md
      - name: Upload combined Python coverage
        if: always()
        # actions/upload-artifact, name python-coverage, coverage.xml and artifacts/python/coverage.json
  full-run-marker:
    name: CI full run
    needs: [quality-checks]
    runs-on: ubuntu-latest
    steps:
      - run: echo "Full CI run completed."
  ci-required-gate:
    name: CI Required Gate
    needs: [quality-checks, full-run-marker]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - env:
          NEEDS: ${{ toJSON(needs) }}
        run: echo "$NEEDS" | jq -e 'all(.[]; .result == "success")'
```

Rationale for the choices that are not forced by a gate:

- Python 3.13: the local `.venv` is CPython 3.13.17 (`.venv/pyvenv.cfg`), `.pre-commit-config.yaml` pins `python3.13` for Black, the harness toolchain baseline is 3.13, and `requires-python = ">=3.12"` admits it. It also lets the job carry the check name the feature-review workflow names for the Python total (`quality-checks7 / Code Quality & Tests (3.13)`), so the reviewer's default `## CI Cross-check` row is reported. Alternative: a plainer job name with the mapping stated in `CLAUDE.md`; the spec author chooses. Either way, `CLAUDE.md` should list the check names.
- `--no-fix`: `[tool.ruff] fix = true` makes `ruff check` rewrite fixable findings and exit 0, so a CI check would pass on an unfixed tree. Keep `fix = true` for local use (the toolchain loop restarts on auto-fix) and pass `--no-fix` in CI.
- Coverage threshold step: coverage.py `--fail-under` checks one combined total when branch measurement is on, so a separate line and branch check needs the JSON totals. The JSON field names (`totals.covered_lines`, `num_statements`, `covered_branches`, `num_branches`) are from coverage.py documentation, not verified in this tree.
- Poetry version: `poetry.lock` header says Poetry 2.1.4; CI pins 2.2.1. Align the CI pin with the local Poetry version used to regenerate the lock (orchestrator to confirm `poetry --version`).
- No Codecov step: it would need the `CODECOV_TOKEN` secret, and no gate reads Codecov.
- `devcontainer-ci.yml` (`Dev Container CI`, job `build`) also triggers on `pull_request` to `main`. S9 counts every check on the head. Its step `devcontainer exec` runs without a prior `devcontainer up`, which is likely to fail (unverified until a run exists). Recommend changing its triggers to `workflow_dispatch` plus `pull_request` with `paths: [".devcontainer/**"]`. A workflow that does not run reports no check, so it neither blocks nor stays pending for S9.

## Q2. Root `CLAUDE.md`

Surfaces that read it (verified by search of `.claude/**`):

| Surface | Expectation |
|---|---|
| `.claude/skills/orchestrate/SKILL.md` `## Prerequisites`; same in `epic-plan`, `parallel-plan`, `parallel-orchestrate`; agents `orchestrator`, `epic-planner`, `parallel-orchestrator`, `parallel-planner` | Tone policy, architectural context, and a "compliance reading order section". |
| `.claude/skills/policy-compliance-order/SKILL.md` | `CLAUDE.md` is item 1 of the reading order, followed by `general-code-change`, `general-unit-test`, and language rules. |
| `.claude/hooks/feature-review-coverage-thresholds.ps1` (via `validate-feature-review-coverage.ps1`) | Line and branch coverage thresholds in the textual form of Q1(e). |
| `.claude/rules/general-unit-test.md`, `.claude/rules/quality-tiers.md`, `feature-review.md`, `feature-review-workflow` | Threshold precedence: `CLAUDE.md` thresholds govern; each metric falls back independently. |
| `.claude/agents/pr-author.md`, `python-typed-engineer.md`, `powershell-typed-engineer.md` | Tone. |
| `.claude/skills/translate-copilot-to-claude/SKILL.md` section 2.6 | Repo-wide tone, policy reading order, architectural overview belong in `CLAUDE.md`; append, never overwrite. |
| `.claude/skills/cleanup-merged-worktrees/SKILL.md`, `owner-directives` | `CLAUDE.md` is policy, not consolidation content; agent messages cannot authorize changes to it (the change here is the owner's feature). |

Proposed section list:

1. `@AGENTS.md` (first line; `AGENTS.md` states `CLAUDE.md` imports it).
2. `## Coverage Thresholds` — placed before any other mention of coverage; one metric per line, for example `- Line coverage >= 85%` and `- Branch coverage >= 75%` (or the recorded interim values, Q9). Do not quote the harness defaults in comparator form above these lines.
3. `## Compliance Reading Order` — `CLAUDE.md`, `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/rules/python-suppressions.md`, `.claude/rules/powershell.md` (the repository has `.ps1` files under `quicken_helper/utilities/developer/`), `.claude/rules/tonality.md`.
4. `## Architecture` — packages `controllers`, `data_model` (`interfaces`, `q_wrapper`, `qif_parsers_emitters`, `excel`), `gui_viewers`, `legacy`, `utilities`; tests mirror under `tests/`.
5. `## Toolchain` — the four Poetry commands and the launcher form `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest`; coverage report locations.
6. `## Trunk and CI` — `main` is the trunk; pull requests target `main`; CI check names (`quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, `CI Required Gate`, step `Enforce Python coverage thresholds`).
7. `## Repository Hygiene` — `artifacts/` is untracked except the push-down record; pushed-down paths in `.push-down-manifest.json` are not edited.

Claude Code may ask for permission on a `CLAUDE.md` write; orchestrator to confirm.

## Q3. Test-Execution Launcher Prerequisites

Verified behavior:

- Built-in `pytest` suite command: `poetry run pytest -n auto` (`Get-TestExecutionPolicyDefault` in `.claude/hooks/test-execution-policy.ps1`). The launcher appends `-m "not integration and not golden"` and `--ignore-glob=*_integration.py`, `--ignore-glob=*_golden.py` and the other suffixes (`Get-TestExecutionLaneArgument` block of the same file).
- The launcher writes `artifacts/test-execution/run-scope.pytest.json` after each run (present: scope `full`, 2026-12-02T12:42Z, about 1.4 seconds, which is consistent with the exit-4 argument error).
- `pytest.ini` exists with only `testpaths = tests`. pytest selects `pytest.ini` before `pyproject.toml`, so `[tool.pytest.ini_options]` is ignored while `pytest.ini` exists.

Required additions:

1. `[tool.poetry.group.dev.dependencies]`: `pytest-xdist` (for example `^3.6`), installed with `env -u VIRTUAL_ENV poetry add --group dev pytest-xdist` so `poetry.lock` is updated (the `enforce-worktree-poetry-venv.ps1` hook denies the command without `env -u VIRTUAL_ENV` when `VIRTUAL_ENV` points elsewhere). `poetry.lock` currently lists `pytest` 8.4.2, `pytest-cov` 7.0.0, `coverage` 7.10.6 and no `pytest-xdist`/`execnet`.
2. Move pytest configuration into `pyproject.toml` and delete `pytest.ini`:

   ```toml
   [tool.pytest.ini_options]
   testpaths = ["tests"]
   markers = [
     "integration: CI-only integration lane, excluded from local gates",
     "golden: CI-only golden lane, excluded from local gates",
   ]
   addopts = "--cov-report=lcov:artifacts/python/lcov.info --cov-report=json:artifacts/python/coverage.json"
   ```

   The `--cov-report` options in `addopts` are inert unless `--cov` is passed, so ordinary runs and the VS Code Test Explorer are unaffected; `-n auto` must not be put in `addopts` (brief `## Test Runtime`). With these, the feature-review command `run-test-suite.sh pytest --cov-report=term-missing --cov` writes the LCOV file the hook reads. (Keeping `pytest.ini` and registering the markers there is the alternative; the skill text says `pyproject.toml`.)
3. Coverage configuration:

   ```toml
   [tool.coverage.run]
   source = ["quicken_helper"]
   branch = true
   relative_files = true
   ```

   `source` selects the product package; it is not an `omit` entry. Whether coverage.py creates `artifacts/python/` for the LCOV and JSON outputs is not verified in this tree; the first launcher run confirms it.
4. `config/test-execution-policy.json`: leave absent. The defaults (lanes, lock, `requireLauncher`) fit this repository, and the file is optional and repository-owned (skill `## Configuration`).
5. `config/test-cadence.json`: leave absent. Without it every suite resolves CURRENT, and the plan uses a local `Phase 0 baseline`. Adding it now would map to CI job names that have no green `push` run on `main` yet.
6. No `conftest.py` exists; markers are not used by any test (searched `tests/` for `pytest.mark.`: only `parametrize`/`skip`-style usages in 7 files, no `integration`/`golden`). `tests/data_model/qif_parsers_emitters/test_emitter_integration_min.py` does not match the `_integration.py` lane suffix and stays in the local gate.

## Q4. Lint Scope

Verified: the only Python files outside `quicken_helper/` and `tests/` are 18 pushed-down files under `.claude/lib/docs/python/` (Glob of `.claude/**/*.py`; none under `.agents`, `.codex`, `config`). No harness rule governs lint scope: `.claude/rules/python-suppressions.md` covers `# noqa` and `# type: ignore` only, and the Coverage Exclusion Policy in `.claude/rules/general-unit-test.md` covers coverage `exclude`/`omit` entries only (SearchScope `.claude/rules/`, patterns `exclude`, `per-file-ignores`, `noqa`, `pyproject`; no lint-scope rule found).

Recommended `pyproject.toml` changes:

```toml
[tool.black]
extend-exclude = '^/(\.claude|\.agents|\.codex|artifacts)/'

[tool.ruff]
extend-exclude = [".claude", ".agents", ".codex", "artifacts"]
force-exclude = true   # pre-commit passes explicit file names

[tool.pyright]
# remove: diagnosticMode = "workspace"  (unrecognized by the CLI; a Pylance setting)
exclude = ["**/__pycache__", ".idea", ".ruff_cache", ".venv", "build", "dist",
           ".claude", ".agents", ".codex", "artifacts", ".dev"]
```

- Black's default exclude does not cover `.claude`; Black passes today, but a later push-down could add unformatted files.
- Pyright: an explicit `exclude` replaces Pyright's defaults (which include dot-directories), so `.claude` is currently analyzed.
- `fix = true` stays; CI uses `--no-fix` (Q1).

## Q5. File-Size Baseline

Verified from `.claude/lib/file-size-policy/FileSizePolicy.psm1` and `.claude/hooks/enforce-file-size-limit.ps1`:

- Counting: logical lines; split on CRLF or LF; a trailing terminator adds no line (`Get-FileSizeLogicalLineCount`).
- Covered: extensions `.py .ps1 .psm1 .ts .tsx .js .cjs .mjs .cs .sh .bats`; not covered when any directory segment is `.git node_modules artifacts coverage dist out virtual docs build .venv venv env __pycache__ .pytest_cache .mypy_cache .ruff_cache .tox .nox htmlcov .vscode-test`, or under `.claude/worktrees/`. Harness trees (`.claude/hooks`, `.claude/lib`, `.claude/skills`) are in scope.
- The hook does not read `config/file-size-baseline.json`. It applies a baseline-free ratchet (`Get-FileSizeHookDecision`): a result above 800 is allowed when the file already existed and the result is not larger than the pre-edit size. The issue statement that the hook blocks the pending `test_merge_tab.py` work is therefore only true for an edit that grows the file.
- The baseline-aware gate (`tests/scripts/ci/FileSizePolicy.RepoGate.Tests.ps1`, `Compare-FileSizeBaselineEntry`) is not present in this repository (`tests/scripts/` has no files). The JSON schema of `config/file-size-baseline.json` is not defined in any file in this tree: unverified.
- `.claude/agents/feature-review.md` `## File Size Advisory`: "Report a covered file above 800 lines that has no entry in `config/file-size-baseline.json`, and any added or increased entry in `config/file-size-baseline.json`, as a blocking policy finding." The section applies to added or modified covered files in the branch diff.

Consequence: creating the baseline file in this feature adds two entries and is a blocking review finding with no remediation other than removing them. Leaving the two files untouched produces no finding. Recommendation: do not author the baseline; replace the draft acceptance criterion with "no covered file in the branch diff exceeds 800 lines". The later unit-test feature that edits `tests/gui_viewers/test_merge_tab.py` must split it to 800 lines or fewer (it is a test file, so a split by test class is feasible); record that constraint in its `.dev/potential/` entry. `quicken_helper/gui_viewers/merge_tab.py` needs the same when it is next modified.

## Q6. `artifacts/` and `.dev/` Handling

- The source repository gitignores `artifacts/` (`.claude/skills/cleanup-merged-worktrees/SKILL.md` "drm-copilot does at `.gitignore:6`"; `epic-plan`, `parallel-orchestrate`, and `parallel-orchestrator` state "the `artifacts/` tree is gitignored"; the brief's CI-only failure class assumes it). Sub-paths the harness writes: `artifacts/orchestration/` (checkpoints, handoff, decision files, ledgers), `artifacts/pr_context.*`, `artifacts/pr_body_<N>.md` and `.receipt.json`, `artifacts/python/`, `artifacts/pester/`, `artifacts/test-execution/`, `artifacts/test-cadence/`.
- Tracked push-down record: `artifacts/claude-customizations/push-down-20261202T122632Z.json` (orchestrator to confirm with `git ls-files artifacts`). The review rule treats a manifest hash change without a push-down summary as Blocking, so keep the record tracked.
- `.gitignore` managed block: lines between `# BEGIN drm-copilot managed ignores` and `# END drm-copilot managed ignores` are written by push-down; place repository-owned lines after the `# END` line.

Recommended lines after the managed block:

```gitignore
# Harness and tool outputs (repository-owned)
/artifacts/*
!/artifacts/claude-customizations/
/.claude/worktrees/
/.coverage
/.coverage.*
/coverage.xml
/htmlcov/
/.pytest_cache/
/pyright.log
/pyright_errors.txt
/gui_errors.txt
```

`/artifacts/*` (contents, not the directory) is required for the `!` re-include to work. `.claude/agent-memory/` stays tracked: its files are in `.push-down-manifest.json`, and the cleanup legs commit it in destinations.

`.dev/` feature folders are committed: the orchestrator stop hook probes `git cat-file -t HEAD:<feature-folder>` (`validate-orchestrator-output-feature-folder.ps1`), and the change-scope allowlist and `-Mode PromotionPr` treat `.dev/active/` and `.dev/potential/` as tracked records. `.dev/` is currently untracked, not ignored (git status).

## Q7. Legacy Document Translation

| Document | Status | Harness replacement | Disposition |
|---|---|---|---|
| `docs/agent-f-work.agent.md` | Open (Status `??`; scope `tests/legacy/test_qif_writer.py`, `test_qif_writer_extra.py`) | `.dev/potential/` entry (tmp_path removal), `.claude/rules/general-unit-test.md` | Archive as `docs/archive/agent-f-work.agent.archive.md` |
| `docs/agent-g-work.agent.md` | Open (`test_qif_to_csv_unit.py`, `test_qfx_to_txn.py`, `test_qdx_probe.py`) | same | Archive |
| `docs/agent-h-work.agent.md` | Open (`test_qif_loader_protocol.py`; `test_core_utilities.py` and `test_category_match_session.py` already fixed) | same | Archive |
| `docs/agent-i-work.agent.md` | Open (`test_merge_tab.py`; `test_category_popout.py` already fixed) | same | Archive |
| `docs/UNIT_TEST_POLICY_VIOLATIONS.md` | Open; its "4 of 11" status is stale; lists `test_core_utilities.py`, `test_category_popout.py`, `test_category_match_session.py` as both fixed and remaining | `.dev/potential/` entry | Archive after the potential entry is written |
| `docs/unit-test-policy.md` | Superseded | `.claude/rules/general-unit-test.md`, `.claude/rules/python.md` | Archive |
| `docs/code-change.instructions.md` | Superseded; duplicate of the `.github` copy | `.claude/rules/general-code-change.md`, `python.md`, `self-explanatory-code-commenting.md` | Archive |
| `.github/code-change.instructions.md` | Superseded; not in `.push-down-manifest.json` | same | Archive |
| `.github/copilot-instructions.md` | Superseded; not in `.push-down-manifest.json` | `CLAUDE.md` + `tonality` (per `translate-copilot-to-claude` table) and `AGENTS.md` | Archive |
| `docs/code-review.md` | Obsolete snapshot (2648 Pyright errors; current Pyright reports 0) | `.dev/` review artifacts | Archive |
| `docs/code-remediation-phase-5-12.md` | Phases 5–11 complete; Phase 12 not started | three `.dev/potential/` entries | Archive after the entries exist (the issue proposes update in place; archiving removes the duplicate status source) |
| `AGENT_C_SUMMARY.md` (root) | Complete (Phase 9.1–9.2, 2025-01-21) | none | Move to `docs/archive/agent-c-summary.archive.md` |
| `docs/README.md` | Current product overview with stale items (Python 3.10+, `qif_converter` clone URL, `pip install -e .`, links to `docs/unit-test-policy.md`) | — | Update in place: Python 3.12+, Poetry install, launcher test command, link to `CLAUDE.md` and `.claude/rules/` |
| `docs/developer-tooling.md` | Current, partly stale (direct `poetry run pytest`, `pytest.ini`, `docs/unit-test-policy.md`, Pyright "tests are currently excluded" is false for the CLI config) | — | Update in place: launcher command, coverage report paths, `CLAUDE.md` reference |
| `.pre-commit-config.yaml` | Current | — | Keep; Ruff `force-exclude` (Q4) makes its explicit-file Ruff run honor the harness exclusion |
| `.vscode/tasks.json` | Current; `Pyright: log output` writes `pyright.log`; `Coverage: Codecov upload` references `CODECOV_TOKEN` | — | Keep; optionally add `-n auto` to the pytest task (brief `## Test Runtime`) |
| `docs/archive/*` (6 files) | Archived | — | Keep unchanged |

Dangling references (verified by search of link targets):

- `docs/code-review.md`: `.github/unit-test-policy.md`, `.github/code-remediation-plan.md` (both missing).
- `.github/code-change.instructions.md`: `../docs/code-remediation-phase-0-4.md` (missing; archived as `docs/archive/code-remediation-phase-0-4.archive.md`); `unit-test-policy.md` resolves to `.github/unit-test-policy.md` (missing).
- `docs/code-change.instructions.md`: `../docs/code-remediation-phase-0-4.md` (missing).
- `.github/copilot-instructions.md`: `../docs/code-remediation-phase-0-4.md` (missing).
- `docs/README.md`: `requirements-dev.txt` (missing; conditional wording).
- `docs/archive/agent-*-work.agent.archive.md`: `docs/agent-work-allocation.md`, `agent-a-work.agent.md` and siblings relative to `docs/archive/` (missing). These are archived records; the acceptance criterion "no retained document references a missing file" should exclude `docs/archive/`.

`.dev/potential/` entries to create (through `mcp__drm-copilot__new_potential_entry`; `.claude/hooks/enforce-promotion-mcp-only.ps1` blocks the script route):

1. Unit-test policy: remove `tmp_path` filesystem I/O from the seven files (verified by search, 42 occurrences): `tests/controllers/test_qif_loader_protocol.py` (2), `tests/gui_viewers/test_merge_tab.py` (3), `tests/legacy/test_qdx_probe.py` (17), `tests/legacy/test_qfx_to_txn.py` (4), `tests/legacy/test_qif_to_csv_unit.py` (2), `tests/legacy/test_qif_writer.py` (8), `tests/legacy/test_qif_writer_extra.py` (6). Constraint: `test_merge_tab.py` (1201 lines) must end at 800 lines or fewer when modified (Q5).
2. Phase 12.1 Cross-reference registry.
3. Phase 12.2 Backgroundable tasks / progress hooks.
4. Phase 12.3 Configurable pipelines.
5. Coverage threshold increase, only when Q9 records an interim threshold.

## Q8. Stale Root Files

Search for `pyright.log`, `pyright_errors`, `gui_errors`, `.coverage`, `AGENT_C_SUMMARY` outside `.dev/`, `.claude/`, `.agents/`, `.codex/`, `artifacts/`: `.vscode/tasks.json` writes `pyright.log` (output, not input); `docs/developer-tooling.md`, `docs/code-review.md`, and `docs/archive/code-remediation-phase-0-4.archive.md` mention them in prose. No workflow, `.pre-commit-config.yaml`, or code reads any of them. Untrack with `git rm --cached` and ignore with the Q6 lines. Tracked status of each file: orchestrator to confirm with `git ls-files`.

## Q9. Coverage Risk and Sequencing

Policy facts:

- Defaults 85% line and 75% branch apply unless root `CLAUDE.md` states others; each metric falls back independently (`.claude/rules/general-unit-test.md`, `.claude/rules/quality-tiers.md`).
- No production file may be excluded; tier-specific lower floors are not used, but a `CLAUDE.md`-stated threshold overrides the default. An interim threshold below the default is therefore permitted only by stating it in `CLAUDE.md`.
- The hook requires a FAIL verdict in the policy audit when repo-wide line coverage is below the governing floor, and blocks when branch coverage is below it, for reviews where `.py` files changed.

Decision rule (as given, confirmed compatible with the hook): when the measured `Phase 0 baseline` line and branch figures meet 85/75, `CLAUDE.md` states 85/75. Otherwise it states the measured figure rounded down to an integer for the failing metric, labeled as an interim threshold with the measurement artifact cited, and a `.dev/potential/` entry records raising it. The CI step `Enforce Python coverage thresholds` uses the same figures.

Plan-format constraints (`.claude/skills/atomic-plan-contract/SKILL.md`):

- `## Phase 0 Requirements`: Phase 0 captures static baselines and one `Phase 0 baseline` run of the test gate, `pytest -n auto` with coverage, recording pass/fail counts, repo-wide coverage, and per-file coverage of in-scope files.
- `## Test Cadence (Mandatory)`: the full suite runs only at the `Phase 0 baseline` and in the final QA loop; every other run is a selection; phase gates measure no coverage.
- `## Coverage Evidence Contract`: numeric values, no `UNVERIFIED`; missing values make the outcome remediation-required.
- No section forbids a non-baseline task inside Phase 0, and none names a prerequisite-fix task. Whether the installed plan validator accepts a tracked-file change in Phase 0 is not verified (`scripts/dev_tools/validate_orchestration_artifacts.py` is absent in this repository, so only the installed MCP validator is available).

Recommended sequence:

1. Phase 0, task 1: static baselines (Black check, Ruff `--no-fix`, Pyright) with one artifact per command under `evidence/baseline/`.
2. Phase 0, task 2: launcher run `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` recorded in its own artifact with `EXIT_CODE: 4` and `ExpectedExitCode: 4` (fail-before evidence for the launcher acceptance criterion).
3. Phase 0, task 3: test-infrastructure prerequisite only (add `pytest-xdist`, move pytest config with markers and `addopts`, add `[tool.coverage.*]`, update `poetry.lock`). No production or test module changes.
4. Phase 0, task 4: the `Phase 0 baseline` run: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing` (G9 requires a terminal report). Record pass/fail counts and line and branch percentages from `artifacts/python/coverage.json` (branch figures come from the JSON report, brief `## Preflight Defect Classes`).
5. A later phase writes `CLAUDE.md` thresholds and the CI step thresholds from that artifact.

Because the feature changes no production Python module, the baseline measures the same product code the final gate measures. If preflight rejects the Phase 0 change, the fallback is: Phase 1 performs task 3 and ends with the coverage baseline run recorded as a non-blocking deviation under `evidence/other/` (an extra full run outside the cadence rule).

## Automation Feasibility

| Step | Human needed? | Recommendation |
|---|---|---|
| Change GitHub default branch `master` to `main` | Owner setting | `scope_change`: out of scope. Not needed: `pr-author` passes `--base <base>` (`.claude/skills/pr-author/SKILL.md`), S9 step 7 requires base `main`, and `pr-base-branch-merge-base` breaks the merge-base tie between `main` and `refactor/typed-data-model` in favor of `main` (tie-breaker order `development`, `main`, `master`). It stays correct only while `refactor/typed-data-model` receives no new commits; orchestrator to confirm `main` exists on `origin` at the same tip. |
| Branch rulesets / required checks | Owner setting | `scope_change`: out of scope; no hook requires a ruleset. |
| `CODECOV_TOKEN` or other secrets | Owner setting | `scope_change`: no Codecov step; no secret needed. |
| GitHub Actions enabled for the repository | Possibly | Orchestrator to confirm with a read-only `gh api repos/{owner}/{repo}/actions/permissions`; if disabled, that is an `external_dependency` halt. |
| Third-party UI | No | Nothing in scope needs one. |
| Writing `CLAUDE.md` | Possibly a permission prompt | Orchestrator to confirm; the owner requested the file in this feature. |

## Numeric Derivation Evidence

- Complete Family: tracked or untracked covered files (extension allowlist of `Test-FileSizeCoveredPath`) outside excluded segments, with more than 800 logical lines.
- Exhaustive Search Scope: repository root, all files with extensions `py sh bats js cjs mjs ts tsx cs` and `ps1 psm1`, including `.claude/` (ripgrep honors `.gitignore`; `.venv` holds its own ignore file).
- Inclusion Rules: covered extension; logical line count above 800.
- Exclusion Rules: excluded directory segments; `.claude/worktrees/`; Markdown, JSON, YAML, TOML.
- Primary Search Strategy or Query Expression: Grep pattern `^` in count mode over glob `*.{py,sh,bats,js,cjs,mjs,ts,tsx,cs}` (160 files) and glob `*.{ps1,psm1}` (328 files); counts filtered for values above 800.
- Primary Member Set: `tests/gui_viewers/test_merge_tab.py` (1201), `quicken_helper/gui_viewers/merge_tab.py` (996).
- Primary Count: 2.
- Cross-check Search Strategy or Query Expression: Read of the final lines of each member and of the nearest boundary files (`tests/utilities/test_converters_scalar.py`, `.claude/lib/regeneration/Invoke-RegenerationPath.ps1`), plus the orchestrator-supplied survey counts in `issue.md`.
- Cross-check Member Set: `test_merge_tab.py` ends at line 1201; `merge_tab.py` ends at line 996; `test_converters_scalar.py` ends at 798 and `Invoke-RegenerationPath.ps1` at 792 (both at or below 800, excluded); `issue.md` lists the same two files with 1201 and 996.
- Cross-check Count: 2.
- Member-set Comparison: both normalized sets are {`quicken_helper/gui_viewers/merge_tab.py`, `tests/gui_viewers/test_merge_tab.py`}; they agree. The count supports an acceptance criterion phrased as "no covered file in the branch diff exceeds 800 lines"; it is not proposed as a baseline entry count (Q5).

## Rejected Alternatives

- Hand-authoring `.github/drm-copilot/ci-required-checks.json`: schema unverifiable in this tree and no local reader; push-down owns it.
- Authoring `config/file-size-baseline.json` now: blocking review finding for added entries (Q5).
- Excluding `.claude/lib/docs/python` through coverage `omit`: prohibited form; `source = ["quicken_helper"]` selects the product package instead.
- Keeping `pytest.ini` and adding a separate `[tool.pytest.ini_options]`: the pyproject table would be ignored.

## Pre-Mortem

- Review checklists: The review could flag `CLAUDE.md` thresholds that do not match the measured baseline, a `## CI Cross-check` row naming a check the workflow does not produce, or added `config/file-size-baseline.json` entries. Mitigation: derive thresholds from the `Phase 0 baseline` JSON report, name the CI job `quality-checks7 / Code Quality & Tests (3.13)` with a step `Enforce Python coverage thresholds` (or state the mapping in `CLAUDE.md`), and do not author the baseline file.
- Coverage: No `.py` file changes, so the hook's Python coverage row does not fire, but the plan's coverage contract still needs numeric baseline and final values; if `artifacts/python/lcov.info` or `coverage.json` is not written, values are missing and the outcome is remediation-required. Mitigation: the `addopts` report options and `[tool.coverage.run] branch = true`, verified by the Phase 0 baseline run; an interim threshold per Q9 if below 85/75.
- Mirror parity: Not applicable to harness mirrors, because no pushed-down file changes; the plan must assert that `.push-down-manifest.json` and every manifest-listed path are unchanged and that `validate_push_down_integration` remains `pass`. The duplicate `docs/` and `.github/` instruction files are archived together so no copy drifts.
- File size: `test_merge_tab.py` (1201) and `merge_tab.py` (996) exceed 800 but are not modified; touching either would be a blocking finding. Mitigation: exclude both from the change set; the feature adds no covered file (YAML, TOML, JSON, and Markdown are not covered extensions).
- Test isolation: `pytest -n auto` runs the suite in parallel for the first time; tests that share module state or the `tmp_path`-based tests may behave differently across workers. Mitigation: the Phase 0 baseline run under xdist is the first observation; a failure caused only by parallel execution is recorded and fixed on both sides, never by reducing workers (the launcher refuses `-n` counts and `-p no:xdist`).
- CI-only behavior: the suite has never run on Linux in CI (no workflow run exists); tkinter availability, case-sensitive paths, CRLF line-ending tests in `tests/legacy/`, and the absence of `.gitattributes` may cause CI-only failures; `devcontainer-ci.yml` may fail on every pull request. Mitigation: restrict `devcontainer-ci.yml` triggers, keep `if: always()` coverage upload for diagnosis, and treat a CI-only failure through `## Remediation Loop — CI-Failure Handling`.
- Evidence: Phase 0 evidence must be one artifact per command with `Timestamp`, `Command`, `EXIT_CODE`, `Output Summary`, and the exit-4 launcher run needs its own artifact with `ExpectedExitCode: 4`; the concurrent checkpoint cannot be validated with the Python CLI because `scripts/dev_tools/` is absent here. Mitigation: name artifacts `<name>.<timestamp>.md` under `evidence/baseline/`, and record the validator route (installed MCP only) as a known limitation in the plan.

## Additional Findings

- `scripts/` does not exist in this repository, so `scripts/dev_tools/validate_orchestration_artifacts.py` (the branch-current plan and concurrent-checkpoint validator the skills name) and `scripts/powershell/PoshQC/PoshQC.psd1` (the `pester` suite module) are unavailable. A future change to the `.ps1` files under `quicken_helper/utilities/developer/` or `tests/utilities/collect-pull-request-context.ps1` cannot run the `pester` launcher suite. Candidate `.dev/potential/` entry.
- `[project]` has no `dependencies`, while runtime dependencies are under `[tool.poetry.dependencies]`; Poetry 2 behavior for this mixed form was not verified here.
