# `ci-upgrade-and-dependabot` — User Story

- Issue: #24
- Owner: repository owner
- Status: Ready for planning
- Last Updated: 2026-12-02
- Spec: `.dev/active/0024-ci-upgrade-and-dependabot/spec.md`

## Story Statement

- As the repository owner, I want the `CI` workflow to pin every action to a verified commit SHA, lint its own workflow files, cancel superseded pull-request runs, and bound every job with a timeout, so that CI results are reproducible, fast to obtain, and not exposed to a moved action tag.
- As the repository owner, I want the coverage thresholds to be stated only in `CLAUDE.md` and read from there by CI, so that the policy and the gate cannot diverge.
- As the repository owner, I want one Dependabot pull request into `main` that contains the version upgrades of every ecosystem in the repository, so that I review and merge dependency upgrades once per cycle instead of once per ecosystem.
- As an orchestration agent, I want the harness-read workflow, job, and step names to stay unchanged, so that the CI green gate and the feature-review CI cross-check keep working without changes.

## Problem / Why

The `CI` workflow delivered by issue #22 is the minimal shape the orchestration harness requires: one quality job, a full-run marker, and one required gate. The repository owner asked for the CI to be upgraded on the model of the reference repository `drm-copilot`, and for a comprehensive Dependabot configuration that produces one pull request containing all version upgrades.

Known gaps in the current workflow, from the issue #22 review:

- Actions are pinned to major-version tags, not commit SHAs.
- The coverage thresholds are stated in both `CLAUDE.md` and `.github/workflows/ci.yml`, and nothing keeps them equal.
- The comment above `pythonPlatform` in `pyproject.toml` still mentions Linux CI, although the quality job runs on `windows-latest`.
- No dependency update automation exists (`.github/dependabot.yml` is absent).
- No workflow lint, concurrency control, dependency review, or scheduled run exists.

From the reference repository this feature takes the static/test split that keeps the job name `quality-checks7 / Code Quality & Tests (3.13)`, the Poetry lock check, the virtualenv cache keying, the required gate over `toJSON(needs)`, and the weekly Dependabot schedule and `dependencies` label. SHA pinning, concurrency, timeouts, and workflow lint are not present in the reference repository (research `## Additional Findings`); they are owner requirements and hardening.

## Personas & Scenarios

- Persona: Repository owner
  - Maintains a Windows-targeted Python and Poetry desktop application and the harness that develops it.
  - Cares about reproducible CI, a single statement of each policy value, and a low review load for routine dependency upgrades.
  - Constraints: the default branch is `master` while the trunk is `main`; default-branch, ruleset, secret, and security settings are changed only by the owner and are outside this feature.
  - Goals: one place to change coverage thresholds; one weekly pull request for all upgrades; CI that fails on an unpinned action or an invalid Dependabot file.
  - Frustrations: thresholds stated twice; tag-pinned actions; no dependency automation.
- Persona: Orchestration agent (CI green gate and feature review)
  - Reads the workflow `CI`, the checks `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`, and the step `Enforce Python coverage thresholds`.
  - Treats any failing or pending check on the pull-request head as not green.
  - Goal: unchanged names and a deterministic gate result.

- Scenario: Owner changes a coverage threshold
  - Trigger: the owner raises the interim thresholds in a later feature.
  - Steps: the owner edits the `- Line coverage >= NN%` and `- Branch coverage >= NN%` lines in `CLAUDE.md` `## Coverage Thresholds` and opens a pull request.
  - Decision: no workflow edit is needed; the step `Enforce Python coverage thresholds` reads the new values.
  - Obstacle: if a line is reworded into another form, the step fails closed and names the required form.
  - Outcome: the CI log prints the measured totals with the thresholds read from `CLAUDE.md`.

- Scenario: A workflow change introduces an unpinned action
  - Trigger: a later change adds `uses: some/action@v1`.
  - Steps: the pull request runs `CI`; the job `Workflow lint` runs `actionlint` and the step `Require commit-SHA pinned actions`.
  - Outcome: `Workflow lint` fails and lists the unpinned line; `CI Required Gate` fails; the pull request is not green until the reference is pinned to a commit SHA with a version comment.

- Scenario: Weekly dependency upgrades after activation
  - Trigger: the owner activates Dependabot by changing the default branch to `main` or by merging `.github/dependabot.yml` into `master` (owner follow-up `dependabot-activation-default-branch`).
  - Steps: on the Monday schedule, Dependabot checks the manifests on `main` for every ecosystem in the group `all-dependencies` and opens or updates one pull request into `main` labelled `dependencies`; `CI` runs on it.
  - Obstacle: one breaking upgrade fails CI for the whole pull request; the owner pushes a fix commit to the Dependabot branch or adds an `ignore` entry.
  - Outcome: one pull request carries the version upgrades of all ecosystems.

- Scenario: Agent verifies the feature pull request
  - Trigger: the S9 CI green gate on this feature's pull request.
  - Steps: the agent reads the newest `CI` run on the head SHA and its checks.
  - Outcome: the three harness-read checks and the new checks `Workflow lint` and `quality-checks7 / Python 3.13 static` conclude `success`.

## Acceptance Criteria

Items marked **CI-dependent** need the CI result on the pull-request head and stay unchecked until the S9 CI green gate records success. The detailed verification commands are in `spec.md` `## Acceptance Criteria` (AC numbers in parentheses).

- [ ] US-1: The workflow `CI` keeps the harness-read names: workflow `CI`, checks `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`, step `Enforce Python coverage thresholds` in the job `quality-checks7 / Code Quality & Tests (3.13)`, and `pull_request` branches `main` and `"epic/**"` (spec AC-1). Verified by file-content check.
- [ ] US-2: `actionlint` run from the repository root exits 0 on the feature head (spec AC-3).
- [ ] US-3: Every external `uses:` reference in `.github/workflows/*.yml` matches `@<40 hex> # v<version>`, and each SHA equals the `gh api repos/<owner>/<action>/commits/<tag> --jq .sha` output for its tag (spec AC-4, AC-5).
- [ ] US-4: Every job in both workflow files sets `timeout-minutes`, both workflow files define pull-request-only concurrency cancellation, and no permission in either file is `write` (spec AC-6, AC-7, AC-8). Verified by file-content check.
- [ ] US-5: The step `Enforce Python coverage thresholds` reads the thresholds from `CLAUDE.md`, fails closed when a threshold line of the required form is missing, and the workflow holds no second copy of the threshold values (spec AC-13, AC-14). Verified by file-content check and the `grep` commands of AC-14 printing nothing.
- [ ] US-6: `uvx --from check-jsonschema==0.40.0 check-jsonschema --builtin-schema vendor.dependabot .github/dependabot.yml` exits 0 locally (spec AC-17).
- [ ] US-7: `.github/dependabot.yml` places every `updates` entry in the single multi-ecosystem group `all-dependencies`, which targets `main` with a weekly schedule, and every supported ecosystem with a manifest in the repository outside `.venv` has an entry (spec AC-18, AC-19).
- [ ] US-8: `docs/developer-tooling.md` documents the CI jobs, the Dependabot mechanism, the activation step, and its limits, and `CLAUDE.md` `## Trunk and CI` lists the new checks and the required threshold line form (spec AC-24, AC-25). Verified by file-content check.
- [ ] US-9: The Dependabot activation dependency and the omitted dependency review are recorded as follow-ups: the `.dev/potential/` entries `dependabot-activation-default-branch` and `dependency-review-job` are filled in, and a deviation record under `evidence/other/` states that the first grouped pull request is not observable in this feature (spec AC-20, AC-26).
- [ ] US-10: `git diff --name-only origin/main...HEAD -- quicken_helper tests` prints nothing, and no path listed in `.push-down-manifest.json` changes (spec AC-27, AC-28).
- [ ] US-11: The `validate_push_down_integration` verdict is `pass` on the final branch head (spec AC-29).
- [ ] US-12 (**CI-dependent**): The newest `CI` `pull_request` run on the pull-request head concludes `success`, with `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate` each concluding `success` on that head SHA (spec AC-31).

## Non-Goals

- No production or test module change (`quicken_helper/`, `tests/`).
- No change to any path listed in `.push-down-manifest.json`.
- No coverage threshold change.
- No change to `master`, the default-branch setting, rulesets, secrets, or repository security settings (dependency graph, Dependabot security updates).
- No observation of the first grouped Dependabot pull request; it depends on owner activation and is a follow-up.
- No `Dependency review` job (dependency graph appears disabled; follow-up `dependency-review-job`).
- No combining workflow, no `schedule` trigger, no change-scope job.
- No Node or TypeScript job; the job structure admits one later without renaming checks.
- No change to `.devcontainer/`, and no Linux test run in the dev container workflow.
