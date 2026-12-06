Timestamp: 2026-12-03T18-05
Command: Invoke-TestCadence.ps1 resolve -Runtime claude -Format evidence -ChildCi integration_only -Suite pytest,jest -FastMode
EXIT_CODE: 3
Output Summary:
- refresh exited 2: config/test-cadence.json is absent in this repository (REFRESH_GH_FAILED).
- inputs: runtime claude; child_ci integration_only; fast_mode true
- run id: none; config state: missing; record state: not-read
- pytest: measured tier none; diagnostic not-run; caps applied none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- jest: measured tier none; diagnostic not-run; caps applied none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- Resolve exit 3 gives CURRENT for the affected suites, per the orchestrate skill.
- This file supersedes test-cadence-tier.2026-12-03T17-10.md, which was resolved with -ChildCi full before the fast-mode directive. The effective cadence of both suites is unchanged.
Runtime tiers: pytest=CURRENT jest=CURRENT
