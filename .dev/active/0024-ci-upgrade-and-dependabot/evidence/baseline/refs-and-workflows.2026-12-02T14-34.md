# Reference State and Workflow References (Phase 0, issue #24)

Timestamp: 2026-12-02T14-34
Command: sh SCRATCH/issue-24-refs.sh (git fetch origin; git rev-parse origin/main origin/master; git merge-base origin/main HEAD; grep -nE 'uses:' .github/workflows/*.yml; MSYS_NO_PATHCONV=1 git show origin/master:.github/workflows/devcontainer-ci.yml)
EXIT_CODE: 0
Output Summary:
- git fetch origin: exit 0.
- origin/main: bae53ceae864a79bf55cc52921b126c4b7af3856
- origin/master: 0e9231c90d88d84508eff287546f5eee3204db7a
- BASE (git merge-base origin/main HEAD): bae53ceae864a79bf55cc52921b126c4b7af3856 (equal to origin/main)
- `uses:` references (5):
  - .github/workflows/ci.yml:30 actions/checkout@v4
  - .github/workflows/ci.yml:33 actions/setup-python@v5
  - .github/workflows/ci.yml:46 actions/cache@v4
  - .github/workflows/ci.yml:102 actions/upload-artifact@v4
  - .github/workflows/devcontainer-ci.yml:14 actions/checkout@v4
- Dev Container CI dispatch availability on origin/master: absent. `git show origin/master:.github/workflows/devcontainer-ci.yml` failed with "path '.github/workflows/devcontainer-ci.yml' exists on disk, but not in 'origin/master'". `.github/workflows/ci.yml` is also absent on origin/master. This matches the preflight observation; the AC-22 orchestrator step takes the deviation-record path.

Plan task: [P0-T2]
