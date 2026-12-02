Timestamp: 2026-12-02T12-59
Command: Invoke-TestCadence.ps1 resolve -Format evidence -Suite pytest -Runtime claude
EXIT_CODE: 3
Output Summary:
- run id: ; config state: missing; record state: not-read; record detail: 
- pytest: seconds ; diagnostic not-run (); measured tier none; caps applied ; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- The preceding `refresh` command exited 2 with reason REFRESH_GH_FAILED because config/test-cadence.json is absent. A resolve exit 3 gives CURRENT for the affected suite.
Result JSON: {"schema_version":1,"command":"resolve","exit_code":3,"errors":[],"resolved_at":"2026-12-02T12:59:58Z","config_state":"missing","record_state":"not-read","record_detail":null,"run_id":null,"inputs":{"runtime":"claude","child_ci":"full","fast_mode":false},"suites":[{"suite":"pytest","seconds":null,"measured_tier":"none","diagnostic_required":false,"diagnostic":"not-run","diagnostic_reasons":[],"caps_applied":[],"effective_cadence":"CURRENT","cadence":{"phase_gates":"selection","phase0_baseline":"local-full","final_qa":"local-full"},"reason":"TIER_CONFIG_MISSING"}]}
