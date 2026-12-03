Timestamp: 2026-12-03T06-12
Command: Invoke-TestCadence.ps1 resolve -Format evidence -ChildCi full -Suite pytest,jest -Runtime claude
EXIT_CODE: 3
Output Summary:
- Preceding refresh exited 2 with reason REFRESH_GH_FAILED because config/test-cadence.json is absent in this repository.
- pytest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- jest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- Resolve exit 3 gives CURRENT for every affected suite, per the orchestrate skill.
Runtime tiers: pytest=CURRENT jest=CURRENT
