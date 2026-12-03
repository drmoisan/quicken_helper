Timestamp: 2026-12-03T06-05
Command: Invoke-TestCadence.ps1 resolve -ChildCi full -Format evidence -Suite jest,pytest -Runtime claude
EXIT_CODE: 3
Output Summary:
- run id: none; config state: missing; record state: not-read
- jest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- pytest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- The repository has no config/test-cadence.json, so resolve exits 3 and the caller applies CURRENT to every suite.
- The preceding refresh call exited 2 with REFRESH_GH_FAILED for the same reason (configuration absent).
- Runtime tiers: jest=CURRENT pytest=CURRENT
