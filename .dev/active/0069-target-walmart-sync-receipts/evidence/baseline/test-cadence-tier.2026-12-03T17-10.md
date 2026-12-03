Timestamp: 2026-12-03T17-10
Command: Invoke-TestCadence.ps1 resolve -Runtime claude -ChildCi full -Suite pytest,jest -Format evidence
EXIT_CODE: 3
Output Summary:
- refresh exited 2: config/test-cadence.json is absent in this repository (REFRESH_GH_FAILED).
- pytest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- jest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- Resolve exit 3 gives CURRENT for the affected suites, per the orchestrate skill.
Runtime tiers: pytest=CURRENT jest=CURRENT
