Timestamp: 2026-12-02T14-25
Plan: .dev/active/0024-ci-upgrade-and-dependabot/plan.2026-12-02T08-57.md

## Fixes Applied In Place

1. [P0-T2] | literal-formatting (validator-blind, Git Bash path conversion) | The task now states that `SCRATCH/issue-24-refs.sh` sets `MSYS_NO_PATHCONV=1` for the `git show origin/master:.github/workflows/devcontainer-ci.yml` call. Observed during preflight: without it, Git Bash rewrote the operand to `origin\master;.github\workflows\devcontainer-ci.yml` and `git show` failed with `ambiguous argument`, which would have recorded `absent` for a reason unrelated to the file. With the variable set, the call reports that the path does not exist in `origin/master`. The assertion (record `present` or `absent`) is unchanged.
2. `## Pre-Mortem` (CI-only behavior bullet) | stale environment fact | Replaced "shellcheck findings that local actionlint skips" with "shellcheck findings that differ between the local shellcheck (on `PATH` in Git Bash) and the runner's shellcheck 0.9.0". Observed during preflight: `command -v shellcheck` resolves in Git Bash, so local actionlint runs shellcheck on `run:` blocks. The [P1-T4] conditional note ("when it is" absent) is unchanged.

No task was added, removed, or reordered.
