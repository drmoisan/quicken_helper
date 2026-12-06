Timestamp: 2026-12-04T01-13
Command: Invoke-TestCadence.ps1 resolve -Suite pytest,jest -ChildCi integration_only -FastMode -Format evidence -Runtime claude
EXIT_CODE: 3
Output Summary:
- config state: missing (config/test-cadence.json is not present in this repository); record state: not-read
- pytest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- jest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- Inputs: runtime claude, child_ci integration_only, fast_mode true. Resolve exit 3 gives CURRENT for the affected suites.
Runtime tiers: pytest=CURRENT jest=CURRENT
