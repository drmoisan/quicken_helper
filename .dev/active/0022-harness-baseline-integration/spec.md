# 2026-12-02-harness-baseline-integration — Spec

- **Issue:** #22
- **Parent (optional):** none
- **Owner:** drmoisan
- **Last Updated:** 2026-12-02T07-40
- **Status:** Draft
- **Version:** 0.1

## Overview

The orchestration harness was upgraded to version 2.0.2 by push-down (commit `6185eae`), and the repository was cloned to a new host. The repository itself has not been adapted to the harness, so the harness gates cannot be satisfied by any feature work. A survey on 2026-12-02 found the following gaps:

- The harness resolves `main` as the trunk. The repository default branch is `master`, last updated 2025-09-01. The working trunk is `refactor/typed-data-model`, 86 commits ahead of `master`, and pull requests #15 to #21 merged into it. A `main` branch was created from that tip on 2026-12-02.
- `.github/workflows/ci.yml` triggers only on `push` and `pull_request` to `main`. No workflow run exists in the repository (`gh run list` returns none). The orchestration CI gate (S9) and the concurrent-review join read checks named by the harness (`CI` workflow, `CI full run`, `CI Required Gate`), which the workflow does not produce.
- `AGENTS.md` states that `CLAUDE.md` imports it. No `CLAUDE.md` exists at the repository root, so the root file that states coverage thresholds and the policy reading order is absent.
- The test-execution launcher runs the `pytest` suite as `poetry run pytest -n auto`. `pytest-xdist` is not a declared dependency, and the `integration` and `golden` markers that the launcher deselects are not registered.
- Two files exceed the 800-line hard limit and no `config/file-size-baseline.json` exists: `tests/gui_viewers/test_merge_tab.py` (1201 lines) and `quicken_helper/gui_viewers/merge_tab.py` (996 lines). The file-size hook blocks an edit that leaves such a file above the limit, which blocks the pending unit-test policy work on `test_merge_tab.py`.
- The legacy process documents under `docs/` describe a superseded workflow: per-agent work files (`docs/agent-f-work.agent.md` to `docs/agent-i-work.agent.md`), `docs/code-change.instructions.md`, `.github/code-change.instructions.md`, `.github/copilot-instructions.md`, `docs/unit-test-policy.md`, and `docs/developer-tooling.md`. They reference files that do not exist (`docs/agent-work-allocation.md`, `.github/unit-test-policy.md`, `.github/code-remediation-plan.md`) and a branch model that is no longer in use.
- Stale generated files are tracked at the repository root: `.coverage`, `pyright.log`, `pyright_errors.txt`, `gui_errors.txt`, and `AGENT_C_SUMMARY.md`.
- The coverage baseline on this host is unknown. The harness applies line coverage of at least 85% and branch coverage of at least 75% unless the root `CLAUDE.md` states other thresholds.


## Behavior

Adapt the repository so that a feature can pass every harness gate from promotion through merge:

1. Add a root `CLAUDE.md` that imports `AGENTS.md`, states the repository architecture summary, the policy reading order, the Python toolchain commands, and the coverage thresholds that govern this repository, set from a measured baseline.
2. Update `.github/workflows/ci.yml` so that pull requests into `main` produce the checks that the harness gates read, including a coverage report, and add the CI data file `.github/drm-copilot/ci-required-checks.json` if the harness requires it for a destination repository.
3. Declare `pytest-xdist`, register the `integration` and `golden` pytest markers, and confirm that the test-execution launcher runs the suite on this host.
4. Add `config/file-size-baseline.json` listing the two legacy files above the hard limit at their current sizes.
5. Translate the legacy process documents into the harness format: archive the superseded per-agent work files and instruction files under `docs/archive/`, record the remaining work as `.dev/potential/` entries, and update `docs/README.md`, `docs/developer-tooling.md`, and `docs/code-remediation-phase-5-12.md` to point to the harness surfaces.
6. Remove the stale generated files from version control and ignore them.
7. Record the trunk decision: `main` is the trunk; `master` and `refactor/typed-data-model` are retained unchanged, and changing the GitHub default branch is left to the repository owner.


## Inputs / Outputs

- Inputs (CLI flags, files, env vars)
- Outputs (artifacts, logs, telemetry)
- Config keys and defaults:
- Versioning or backward-compatibility constraints:

## API / CLI Surface

List commands, flags, request/response shapes, and examples.
- Example invocations with expected outputs (concise):
- Contracts and validation rules:

## Data & State

Data flow, storage, or state changes introduced by this feature.
- Data transformations and invariants:
- Caching or persistence details:
- Migration or backfill requirements (if any):

## Constraints & Risks

- No production Python module changes behavior. The change set is configuration, workflow, documentation, and repository hygiene.
- No production file may be excluded from coverage measurement. If measured coverage is below the default thresholds, the threshold decision must be explicit and recorded; it must not be met by exclusion.
- A workflow change needs a green run on the branch head before merge.
- Pushed-down files listed in `.push-down-manifest.json` must not be edited; an edit would be reported as a manifest hash mismatch.
- The GitHub default-branch setting and branch rulesets are owner settings and are out of scope.


## Implementation Strategy

- Implementation scope (what changes, not sequencing):
- New classes/functions/commands to add or update:
- Dependency changes (new/removed packages) and rationale:
- Logging/telemetry additions and locations:
- Rollout plan (feature flags, staged deploys, fallback path):

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests or demos
- [ ] Behavior matches acceptance criteria in all documented environments
- [ ] Tests updated/added (unit/integration as applicable)
- [ ] Edge cases and error handling covered by tests
- [ ] Docs updated (README, .dev/active/... links)
- [ ] Telemetry/logging added or updated (if applicable)
- [ ] Toolchain pass completed (format → lint → type-check → test)

## Seeded Test Conditions (from potential)
- [ ] Full pytest suite through the launcher, with coverage, on this host
- [ ] CI run on the pull-request head
- [ ] `validate_push_down_integration` verdict remains `pass`
