# Final QC: Jest gate (P6-T4)

Timestamp: 2026-12-05T23-49
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage
EXIT_CODE: 0
Head: 87c168720380a163435b4ec2fc5fa786798802ff
Pass type: full
Tier: CURRENT
Restart reason: P6-T6 of the first pass found a change to `contracts/sidecar-protocol/v1/common.schema.json` outside the two `grocery` objects; fixed in commit `87c168720380a163435b4ec2fc5fa786798802ff`
Trigger files: contracts/sidecar-protocol/v1/common.schema.json
Duration seconds: 5
Output Summary:
- One full Jest coverage run through the launcher on a clean tree. Jest reported 4.047 seconds.
- Test suites: 87 passed, 0 failed. Tests: 930 passed, 0 failed. Snapshots: 0. `Phase 0 baseline`: 75 suites and 739 tests passed, 0 failed.
- Repo-wide totals from `artifacts/typescript/coverage/coverage-summary.json`: lines 100% (2336 of 2336); branches 100% (1434 of 1434); statements 100% (2372 of 2372); functions 100% (727 of 727). `Phase 0 baseline`: 100% on all four metrics.
- Every per-file threshold of `jest.config.cjs` was met (exit code 0); the lowest metric of any measured file is 100%.
- The first pass, on head `97429315c687196451bbff2158ed4e6f6d22a407`, also exited 0 with 930 passed and the same totals.
- Per-file figures were read with a helper script under SCRATCH (`issue-70-p6-jest-cov.cjs`); the test output was written to `SCRATCH/issue-70-p6-jest.log`.
