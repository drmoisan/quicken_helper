# Preflight fixes (issue #28)

Timestamp: 2026-12-02T16-54
Plan: .dev/active/0028-convert-tab-empty-input-path-guard/plan.2026-12-02T11-50.md

1. [P2-T5]: template location cited as `.dev/templates/policy_audit/`, which does not exist in the repository. Changed to `SCRATCH/templates/`, where the three review templates exist.
2. AC-5 row: `git grep` cannot inspect diff additions. Replaced with a `git diff` against the merge base of `origin/main` and `HEAD` searched for added lines containing `noqa` or `type: ignore`; the existing `type: ignore[misc]` lines are context, not additions.
3. AC-4 row: the CI test job runs on Windows and the Linux job runs static checks only. Reworded the check to match the CI shape.
