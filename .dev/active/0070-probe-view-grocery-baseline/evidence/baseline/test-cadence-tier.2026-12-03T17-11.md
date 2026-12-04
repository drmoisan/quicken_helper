Timestamp: 2026-12-03T17-11
Command: Invoke-TestCadence.ps1 resolve -Suite pytest,jest -Runtime claude -ChildCi full -Format evidence
EXIT_CODE: 3
Output Summary:
- config state: missing (config/test-cadence.json is absent in this repository); the preceding refresh exited 2 with REFRESH_GH_FAILED for the same reason.
- pytest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- jest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- Resolve exit 3 gives CURRENT for the affected suites (orchestrate skill, Runtime Tier Before Planning).
Runtime tiers: pytest=CURRENT jest=CURRENT
