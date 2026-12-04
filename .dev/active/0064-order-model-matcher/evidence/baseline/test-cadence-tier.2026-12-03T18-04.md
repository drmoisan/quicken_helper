# Test Cadence Tier Resolution (fast mode)

Timestamp: 2026-12-03T18-04
Command: Invoke-TestCadence.ps1 resolve -Runtime claude -ChildCi integration_only -Suite pytest,jest -FastMode -Format evidence
EXIT_CODE: 3
Output Summary:
- Preceded by Invoke-TestCadence.ps1 refresh, which exited 2 (configuration: config/test-cadence.json is absent; record not written).
- run id: none; config state: missing; record state: not-read.
- pytest: measured tier none; diagnostic not-run; caps applied none; effective cadence CURRENT; reason TIER_CONFIG_MISSING.
- jest: measured tier none; diagnostic not-run; caps applied none; effective cadence CURRENT; reason TIER_CONFIG_MISSING.
- Inputs recorded by the resolver: runtime claude, child_ci integration_only, fast_mode true.
- Both commands ran through a sh launcher under SCRATCH. Per the orchestrate skill, a resolve exit 3 gives CURRENT for the affected suites.
- Supersedes test-cadence-tier.2026-12-03T17-09.md, which was written without the -ChildCi integration_only and -FastMode inputs.

Runtime tiers: pytest=CURRENT jest=CURRENT
Reason: config/test-cadence.json absent; tier resolution unavailable; CURRENT applies.
