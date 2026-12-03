# harness-baseline-integration (Issue #22)

- Date captured: 2026-12-02
- Author: repository owner
- Status: Promoted -> .dev/active/0022-harness-baseline-integration/ (Issue #22)

- Issue: #22
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/22
- Last Updated: 2026-12-02
- Work Mode: full-feature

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

## Proposed Behavior

Adapt the repository so that a feature can pass every harness gate from promotion through merge:

1. Add a root `CLAUDE.md` that imports `AGENTS.md`, states the repository architecture summary, the policy reading order, the Python toolchain commands, and the coverage thresholds that govern this repository, set from a measured baseline.
2. Update `.github/workflows/ci.yml` so that pull requests into `main` produce the checks that the harness gates read, including a coverage report, and add the CI data file `.github/drm-copilot/ci-required-checks.json` if the harness requires it for a destination repository.
3. Declare `pytest-xdist`, register the `integration` and `golden` pytest markers, and confirm that the test-execution launcher runs the suite on this host.
4. Add `config/file-size-baseline.json` listing the two legacy files above the hard limit at their current sizes.
5. Translate the legacy process documents into the harness format: archive the superseded per-agent work files and instruction files under `docs/archive/`, record the remaining work as `.dev/potential/` entries, and update `docs/README.md`, `docs/developer-tooling.md`, and `docs/code-remediation-phase-5-12.md` to point to the harness surfaces.
6. Remove the stale generated files from version control and ignore them.
7. Record the trunk decision: `main` is the trunk; `master` and `refactor/typed-data-model` are retained unchanged, and changing the GitHub default branch is left to the repository owner.

## Acceptance Criteria (early draft)

- [ ] A root `CLAUDE.md` exists, imports `AGENTS.md`, and states the coverage thresholds and the policy reading order.
- [ ] A pull request into `main` starts a workflow named `CI` whose checks satisfy the orchestration CI gate, and the run is green on the pull-request head.
- [ ] `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` exits 0 on this host with `pytest-xdist` declared in `pyproject.toml` and `poetry.lock`.
- [ ] Black, Ruff, and Pyright pass with zero errors.
- [ ] `config/file-size-baseline.json` lists every tracked production, test, and script file above 800 lines at its current size.
- [ ] No legacy per-agent work file or superseded instruction file remains outside `docs/archive/`, and no retained document references a missing file.
- [ ] `.coverage`, `pyright.log`, `pyright_errors.txt`, and `gui_errors.txt` are untracked and ignored.
- [ ] Measured line and branch coverage are recorded in the feature evidence, and the thresholds in `CLAUDE.md` are consistent with the harness coverage policy.

## Constraints & Risks

- No production Python module changes behavior. The change set is configuration, workflow, documentation, and repository hygiene.
- No production file may be excluded from coverage measurement. If measured coverage is below the default thresholds, the threshold decision must be explicit and recorded; it must not be met by exclusion.
- A workflow change needs a green run on the branch head before merge.
- Pushed-down files listed in `.push-down-manifest.json` must not be edited; an edit would be reported as a manifest hash mismatch.
- The GitHub default-branch setting and branch rulesets are owner settings and are out of scope.

## Test Conditions to Consider

- [ ] Full pytest suite through the launcher, with coverage, on this host
- [ ] CI run on the pull-request head
- [ ] `validate_push_down_integration` verdict remains `pass`

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/harness-baseline-integration/` folder from the template
