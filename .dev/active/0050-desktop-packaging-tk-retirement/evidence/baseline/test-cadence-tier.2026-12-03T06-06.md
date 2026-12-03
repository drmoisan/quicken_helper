Timestamp: 2026-12-03T06-06
Command: Invoke-TestCadence.ps1 resolve -ChildCi full -Runtime claude -Format evidence -Suite pytest
EXIT_CODE: 3
Output Summary:
- refresh exited 2 (REFRESH_GH_FAILED): config/test-cadence.json is absent in this repository.
- pytest: measured tier none; effective cadence CURRENT; reason TIER_CONFIG_MISSING.
- jest (root package, created by upstream child desktop-frontend-toolchain): not resolvable before the upstream merge and has no config entry; effective cadence CURRENT.
- Resolve exit 3 gives CURRENT for every affected suite, per `### Runtime Tier Before Planning (issue #1244)` in the orchestrate skill.

Runtime tiers: pytest=CURRENT jest=CURRENT
