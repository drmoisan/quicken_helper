Timestamp: 2026-12-03T06-05
Command: Invoke-TestCadence.ps1 resolve -Suite jest,pytest -Format evidence -ChildCi full -Runtime claude
EXIT_CODE: 3
Output Summary:
- run id: none; config state: missing; record state: not-read
- jest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- pytest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- The preceding refresh exited 2 because config/test-cadence.json is absent in this repository; a resolve exit 3 gives CURRENT for every suite.
Runtime tiers: jest=CURRENT pytest=CURRENT
