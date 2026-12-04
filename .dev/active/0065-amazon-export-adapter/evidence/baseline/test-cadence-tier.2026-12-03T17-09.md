Timestamp: 2026-12-03T17-09
Command: Invoke-TestCadence.ps1 resolve -Suite pytest,jest -ChildCi full -Format evidence -Runtime claude
EXIT_CODE: 3
Output Summary:
- config state: missing (config/test-cadence.json is not present in this repository); record state: not-read
- pytest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- jest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- Resolve exit 3 gives CURRENT for the affected suites, per `### Runtime Tier Before Planning (issue #1244)` of the orchestrate skill.
Runtime tiers: pytest=CURRENT jest=CURRENT
