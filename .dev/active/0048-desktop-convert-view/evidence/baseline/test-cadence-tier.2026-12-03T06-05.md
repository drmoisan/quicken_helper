Timestamp: 2026-12-03T06-05
Command: Invoke-TestCadence.ps1 resolve -ChildCi full -Format evidence -Suite pytest,jest -Runtime claude
EXIT_CODE: 3
Output Summary:
- Preceding refresh exited 2: config/test-cadence.json is absent in this repository.
- pytest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- jest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- Resolve exit 3 gives CURRENT for the affected suites per the orchestrate skill (Runtime Tier Before Planning).
Runtime tiers: pytest=CURRENT jest=CURRENT
