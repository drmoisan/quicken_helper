Timestamp: 2026-12-02T14-32
Plan: .dev/active/0024-ci-upgrade-and-dependabot/plan.2026-12-02T08-57.md
Round: preflight round two (final)

## Fixes Applied In Place

1. [P2-T3] | task text inconsistent with its own assertion | The acceptance asserts the token `Etc/UTC` in `## Continuous Integration and Dependabot`, but the content instruction did not ask for the schedule. The Dependabot mechanism description now reads "one multi-ecosystem group `all-dependencies` into `main`, on the weekly Monday 07:00 `Etc/UTC` schedule". The asserted token set is unchanged.
2. [P1-T5] | acceptance wording not satisfiable as written | The acceptance required the Python helper to print a PASS line "for each bullet above", which includes the shell-script bullet that `SCRATCH/issue-24-grep-checks.sh` verifies, not the helper. The clause now reads "for each bullet above other than the shell-script bullet"; the shell-script bullet stays covered by the unchanged clause "every `grep` command prints nothing and the script exits 0".

No task was added, removed, or reordered.
