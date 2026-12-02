# `2026-12-02-harness-baseline-integration` — User Story

- Issue: #22
- Owner: drmoisan
- Status: Draft
- Last Updated: 2026-12-02T07-40

## Story Statement

- As a ..., I want ..., so that ...
- As a ..., I want ..., so that ...

## Problem / Why

The orchestration harness was upgraded to version 2.0.2 by push-down (commit `6185eae`), and the repository was cloned to a new host. The repository itself has not been adapted to the harness, so the harness gates cannot be satisfied by any feature work. A survey on 2026-12-02 found the following gaps:

- The harness resolves `main` as the trunk. The repository default branch is `master`, last updated 2025-09-01. The working trunk is `refactor/typed-data-model`, 86 commits ahead of `master`, and pull requests #15 to #21 merged into it. A `main` branch was created from that tip on 2026-12-02.
- `.github/workflows/ci.yml` triggers only on `push` and `pull_request` to `main`. No workflow run exists in the repository (`gh run list` returns none). The orchestration CI gate (S9) and the concurrent-review join read checks named by the harness (`CI` workflow, `CI full run`, `CI Required Gate`), which the workflow does not produce.
- `AGENTS.md` states that `CLAUDE.md` imports it. No `CLAUDE.md` exists at the repository root, so the root file that states coverage thresholds and the policy reading order is absent.
- The test-execution launcher runs the `pytest` suite as `poetry run pytest -n auto`. `pytest-xdist` is not a declared dependency, and the `integration` and `golden` markers that the launcher deselects are not registered.
- Two files exceed the 800-line hard limit and no `config/file-size-baseline.json` exists: `tests/gui_viewers/test_merge_tab.py` (1201 lines) and `quicken_helper/gui_viewers/merge_tab.py` (996 lines). The file-size hook blocks an edit that leaves such a file above the limit, which blocks the pending unit-test policy work on `test_merge_tab.py`.
- The legacy process documents under `docs/` describe a superseded workflow: per-agent work files (`docs/agent-f-work.agent.md` to `docs/agent-i-work.agent.md`), `docs/code-change.instructions.md`, `.github/code-change.instructions.md`, `.github/copilot-instructions.md`, `docs/unit-test-policy.md`, and `docs/developer-tooling.md`. They reference files that do not exist (`docs/agent-work-allocation.md`, `.github/unit-test-policy.md`, `.github/code-remediation-plan.md`) and a branch model that is no longer in use.
- Stale generated files are tracked at the repository root: `.coverage`, `pyright.log`, `pyright_errors.txt`, `gui_errors.txt`, and `AGENT_C_SUMMARY.md`.
- The coverage baseline on this host is unknown. The harness applies line coverage of at least 85% and branch coverage of at least 75% unless the root `CLAUDE.md` states other thresholds.


## Personas & Scenarios

- Persona: ...
  - who the user is
  - what they care about
  - their constraints
  - their goals and frustrations
  - their context and motivations
- Scenario: ...
  - A concrete, step-by-step narrative that describes how a user accomplishes a goal in a real-world context using the system.
  - who is acting?
  - what triggered the action?
  - what steps do they take?
  - what obstacles or decisions occur?
  - what outcome do they expect?


## Acceptance Criteria

- [ ] A root `CLAUDE.md` exists, imports `AGENTS.md`, and states the coverage thresholds and the policy reading order.
- [ ] A pull request into `main` starts a workflow named `CI` whose checks satisfy the orchestration CI gate, and the run is green on the pull-request head.
- [ ] `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` exits 0 on this host with `pytest-xdist` declared in `pyproject.toml` and `poetry.lock`.
- [ ] Black, Ruff, and Pyright pass with zero errors.
- [ ] `config/file-size-baseline.json` lists every tracked production, test, and script file above 800 lines at its current size.
- [ ] No legacy per-agent work file or superseded instruction file remains outside `docs/archive/`, and no retained document references a missing file.
- [ ] `.coverage`, `pyright.log`, `pyright_errors.txt`, and `gui_errors.txt` are untracked and ignored.
- [ ] Measured line and branch coverage are recorded in the feature evidence, and the thresholds in `CLAUDE.md` are consistent with the harness coverage policy.


## Non-Goals

Call out what is explicitly excluded from this feature.
