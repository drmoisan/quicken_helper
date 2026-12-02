# dependabot-activation-default-branch (Potential)

- Date captured: 2026-12-02
- Author: repository owner
- Status: Draft

## Problem / Why

Issue #24 added `.github/dependabot.yml` on the trunk `main`. GitHub reads the Dependabot configuration only from the default branch, and the default branch of this repository is `master`. Until the configuration is on the default branch, Dependabot opens no version-update pull request, so the grouped update mechanism delivered by issue #24 has not run.

## Proposed Behavior

The repository owner activates the configuration with one of two options:

- Option 1 (simplest): change the default branch to main in the repository settings. Dependabot then reads `.github/dependabot.yml` from `main` directly; the group-level `target-branch: main` equals the default branch and is harmless. Scheduled and dispatched workflows on `main` also become possible.
- Option 2: merge .github/dependabot.yml into master through a pull request into `master`. Dependabot then reads the configuration from `master`, checks the manifests on `main` because of the group-level `target-branch: main`, and opens the grouped pull request into `main`. Every later edit of the configuration must also reach `master`.

## Acceptance Criteria (early draft)

- [ ] The configuration is on the default branch through one of the two options.
- [ ] The first grouped Dependabot pull request targets main, contains the updates of every ecosystem in the group `all-dependencies`, and carries the label `dependencies`.
- [ ] The CI run of that pull request is green (`CI Required Gate` succeeds).
- [ ] The Dependabot view of the dependency graph shows no configuration error for `.github/dependabot.yml`.

## Constraints & Risks

- Support of the `pre-commit` and `devcontainers` ecosystems inside a multi-ecosystem group is accepted by the schema but not confirmed by GitHub documentation. If GitHub reports a configuration error for one of them, remove that entry; it then receives no updates.
- Whether Dependabot updates `poetry.lock` and the Poetry `dev` and `lint` groups together with `pyproject.toml` is not confirmed; the first grouped pull request shows it.
- One breaking update fails CI for the whole grouped pull request (coupled failure). Responses: a fix commit on the Dependabot branch, or an `ignore` entry for that dependency and version.
- Dependabot security updates are separate from the group and always target the default branch; with option 2 they target `master`.
- The `devcontainers` entry updates Feature versions only, not the base image tag.

## Test Conditions to Consider

- [ ] After activation, the next scheduled run (Monday 07:00 `Etc/UTC`) opens exactly one pull request into `main`.
- [ ] The pull request includes `pyproject.toml` and `poetry.lock` changes when Python updates exist, and `poetry check --lock` passes in its CI run.
- [ ] The pull request updates the commit-SHA pins and their version comments in `.github/workflows/` when action updates exist.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/dependabot-activation-default-branch/` folder from the template
