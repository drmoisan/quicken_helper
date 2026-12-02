# SHA Pin Check Baseline (Phase 0, issue #24; fail-before for AC-4)

Timestamp: 2026-12-02T14-34
Command: sh SCRATCH/issue-24-pin-check-research.sh (the research Q2 pipeline of the step `Require commit-SHA pinned actions`, run from the repository root against the unchanged workflow files)
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary:
- The check fails before the change, as expected. Unpinned references listed:
  - .github/workflows/ci.yml:30: uses: actions/checkout@v4
  - .github/workflows/ci.yml:33: uses: actions/setup-python@v5
  - .github/workflows/ci.yml:46: uses: actions/cache@v4
  - .github/workflows/ci.yml:102: uses: actions/upload-artifact@v4
  - .github/workflows/devcontainer-ci.yml:14: uses: actions/checkout@v4

Plan task: [P0-T2]
