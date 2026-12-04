Timestamp: 2026-12-03T18-04
Command: Invoke-TestCadence.ps1 resolve -Runtime claude -Format evidence -Suite pytest,jest -ChildCi integration_only -FastMode
EXIT_CODE: 3
Output Summary:
- run id: none; config state: missing; record state: not-read.
- inputs: runtime claude; child_ci integration_only; fast_mode true.
- pytest: measured tier none; caps applied none; effective cadence CURRENT; reason TIER_CONFIG_MISSING.
- jest: measured tier none; caps applied none; effective cadence CURRENT; reason TIER_CONFIG_MISSING.
- The preceding refresh exited 2 (REFRESH_GH_FAILED) because config/test-cadence.json is absent in this repository; per the orchestrate skill, a resolve exit 3 gives CURRENT for the affected suites.
- Supersedes test-cadence-tier.2026-12-03T17-08.md, which was resolved without -ChildCi integration_only and -FastMode.
Runtime tiers: pytest=CURRENT jest=CURRENT
