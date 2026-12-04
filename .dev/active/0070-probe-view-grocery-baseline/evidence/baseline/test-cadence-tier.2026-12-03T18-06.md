Timestamp: 2026-12-03T18-06
Command: Invoke-TestCadence.ps1 resolve -Runtime claude -Format evidence -ChildCi integration_only -FastMode -Suite pytest,jest
EXIT_CODE: 3
Output Summary:
- inputs: runtime claude; child_ci integration_only; fast_mode true.
- config state: missing (config/test-cadence.json is absent in this repository); the preceding refresh exited 2 with REFRESH_GH_FAILED for the same reason.
- pytest: measured tier none; diagnostic not-run; caps applied none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- jest: measured tier none; diagnostic not-run; caps applied none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- Resolve exit 3 gives CURRENT for the affected suites (orchestrate skill, Runtime Tier Before Planning). This file supersedes test-cadence-tier.2026-12-03T17-11.md, which was resolved without the fast-mode and child CI flags.
Runtime tiers: pytest=CURRENT jest=CURRENT
