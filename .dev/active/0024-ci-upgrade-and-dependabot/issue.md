# ci-upgrade-and-dependabot (Issue #24)

- Date captured: 2026-12-02
- Author: repository owner
- Status: Promoted -> .dev/active/0024-ci-upgrade-and-dependabot/ (Issue #24)

- Issue: #24
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/24
- Last Updated: 2026-12-02
- Work Mode: full-feature

## Problem / Why

The `CI` workflow delivered by issue #22 is the minimal shape the orchestration harness requires: one quality job, a full-run marker, and one required gate. The repository owner asked for the CI to be upgraded on the model of the public repository `drmoisan/drm-copilot`, and for a comprehensive Dependabot configuration that produces only one pull request containing all upgrades.

Known gaps in the current workflow, from the issue #22 review:

- Actions are pinned to major-version tags, not commit SHAs.
- The coverage thresholds are stated in both `CLAUDE.md` and `.github/workflows/ci.yml`, and nothing keeps them equal.
- The comment above `pythonPlatform` in `pyproject.toml` still mentions Linux CI, although the quality job runs on `windows-latest`.
- No dependency update automation exists (`.github/dependabot.yml` is absent).
- No workflow lint, concurrency control, dependency review, or scheduled run exists.

## Proposed Behavior

- Upgrade `.github/workflows/ci.yml` using the patterns of the `drmoisan/drm-copilot` CI that apply to a Python and Poetry project: commit-SHA pinned actions, concurrency cancellation for superseded runs, least-privilege permissions, change detection or job splitting where it reduces run time, workflow linting (for example `actionlint`), a timeout on every job, and a single source of truth for the coverage thresholds (the CI step reads them from `CLAUDE.md`).
- Keep the names the harness reads: workflow `CI`, jobs `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate`, step `Enforce Python coverage thresholds`, and the `pull_request` branches `main` and `epic/**`.
- Add `.github/dependabot.yml` covering every ecosystem present (`pip` for Poetry, `github-actions`, and `devcontainers` or `docker` if present), with grouping so that updates arrive in as few pull requests as Dependabot supports. If Dependabot cannot place all ecosystems in one pull request by configuration alone, add a workflow that combines the open Dependabot pull requests into exactly one pull request, so the owner receives one pull request with all upgrades.
- Dependabot pull requests target `main`.

## Acceptance Criteria (early draft)

- [ ] The upgraded `CI` workflow is green on the pull-request head with the three harness check names unchanged.
- [ ] Every action reference in `.github/workflows/` is pinned to a full commit SHA with the version in a comment.
- [ ] The coverage thresholds are defined in one place.
- [ ] `.github/dependabot.yml` is valid and covers every ecosystem present in the repository.
- [ ] The update automation yields one pull request containing all upgrades; the mechanism and its limits are documented.
- [ ] The workflow files pass a workflow linter.

## Constraints & Risks

- The harness gates read the workflow and check names; they must not change.
- The default branch is `master` while the trunk is `main`. Dependabot reads its configuration from the default branch unless `target-branch` is set, and scheduled workflows run from the default branch. The research must establish what works without changing the default-branch setting, which is an owner setting, and state what does not.
- A combining workflow needs write permissions for contents and pull requests; pull requests created with the default `GITHUB_TOKEN` do not trigger CI runs. The research must state how the single pull request gets a CI run.
- Later work adds a Node and TypeScript leg (React and Electron); the workflow structure should admit it without renaming checks.
- No production or test module changes.

## Test Conditions to Consider

- [ ] Workflow lint on every workflow file
- [ ] CI run on the pull-request head
- [ ] Dependabot configuration validation
- [ ] A dry run or first run of the combining mechanism, if one is added

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create the `.dev/active/` feature folder from the template
