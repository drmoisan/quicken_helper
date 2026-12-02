# Deviation: First Grouped Dependabot Pull Request (issue #24)

Timestamp: 2026-12-02T14-44
Command: none (record of an activation-dependent check that cannot run in this feature)
EXIT_CODE: 0
Severity: non-blocking
Output Summary:
- The first grouped Dependabot pull request is not observable in this feature.
- Reason: GitHub reads `.github/dependabot.yml` only from the default branch. The default branch is `master`, and this feature changes neither `master` nor the default-branch setting (spec `### Non-goals`). The configuration delivered on `main` therefore stays inactive, and no Dependabot version-update pull request is opened until the repository owner activates it.
- What was verified instead: the configuration passes the Dependabot schema check (`evidence/qa-gates/dependabot-schema.*.md`, AC-17) and the structure check (`evidence/qa-gates/workflow-content-check.*.md`, AC-18, AC-19).
- Follow-up: `.dev/potential/2026-12-02-dependabot-activation-default-branch.md` records the two activation options and the check that the first grouped pull request targets `main`, carries the label `dependencies`, and has a green CI run.

Plan task: [P2-T4]
