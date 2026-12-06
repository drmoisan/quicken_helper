Timestamp: 2026-12-03T17-09
Command: Invoke-TestCadence.ps1 resolve -Suite pytest,jest -Format evidence -Runtime claude
EXIT_CODE: 3
Output Summary:
- run id: ; config state: missing; record state: not-read; record detail: 
- pytest: seconds ; diagnostic not-run (); measured tier none; caps applied ; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- jest: seconds ; diagnostic not-run (); measured tier none; caps applied ; effective cadence CURRENT; reason TIER_CONFIG_MISSING
Result JSON: {"schema_version":1,"command":"resolve","exit_code":3,"errors":[],"resolved_at":"2026-12-03T17:09:56Z","config_state":"missing","record_state":"not-read","record_detail":null,"run_id":null,"inputs":{"runtime":"claude","child_ci":"full","fast_mode":false},"suites":[{"suite":"pytest","seconds":null,"measured_tier":"none","diagnostic_required":false,"diagnostic":"not-run","diagnostic_reasons":[],"caps_applied":[],"effective_cadence":"CURRENT","cadence":{"phase_gates":"selection","phase0_baseline":"local-full","final_qa":"local-full"},"reason":"TIER_CONFIG_MISSING"},{"suite":"jest","seconds":null,"measured_tier":"none","diagnostic_required":false,"diagnostic":"not-run","diagnostic_reasons":[],"caps_applied":[],"effective_cadence":"CURRENT","cadence":{"phase_gates":"selection","phase0_baseline":"local-full","final_qa":"local-full"},"reason":"TIER_CONFIG_MISSING"}]}
- The preceding refresh command exited 2 (config/test-cadence.json absent). A resolve exit 3 gives CURRENT for each affected suite.
