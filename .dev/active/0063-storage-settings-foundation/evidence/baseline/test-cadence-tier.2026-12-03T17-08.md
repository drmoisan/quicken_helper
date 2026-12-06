Timestamp: 2026-12-03T17-08
Command: Invoke-TestCadence.ps1 resolve -Suite pytest,jest -Format evidence -Runtime claude -ChildCi full
EXIT_CODE: 3
Output Summary:
- run id: none; config state: missing; record state: not-read.
- pytest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING.
- jest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING.
- The preceding refresh exited 2 because config/test-cadence.json is absent in this repository; per the orchestrate skill, a resolve exit 3 gives CURRENT for the affected suites.
Runtime tiers: pytest=CURRENT jest=CURRENT
