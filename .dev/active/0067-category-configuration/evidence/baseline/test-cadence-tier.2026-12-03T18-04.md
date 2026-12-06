{"schema_version":1,"command":"refresh","exit_code":2,"errors":["configuration: config/test-cadence.json (or -ConfigPath) is absent."],"run_id":null,"record_written":false,"reason":"REFRESH_GH_FAILED"}
refresh_exit=2
Timestamp: 2026-12-03T18-04
Command: Invoke-TestCadence.ps1 resolve -FastMode -Suite jest,pytest -Format evidence -Runtime claude -ChildCi integration_only
EXIT_CODE: 3
Output Summary:
- run id: ; config state: missing; record state: not-read; record detail: 
- jest: seconds ; diagnostic not-run (); measured tier none; caps applied ; effective cadence CURRENT; reason TIER_CONFIG_MISSING
- pytest: seconds ; diagnostic not-run (); measured tier none; caps applied ; effective cadence CURRENT; reason TIER_CONFIG_MISSING
Result JSON: {"schema_version":1,"command":"resolve","exit_code":3,"errors":[],"resolved_at":"2026-12-03T18:04:52Z","config_state":"missing","record_state":"not-read","record_detail":null,"run_id":null,"inputs":{"runtime":"claude","child_ci":"integration_only","fast_mode":true},"suites":[{"suite":"jest","seconds":null,"measured_tier":"none","diagnostic_required":false,"diagnostic":"not-run","diagnostic_reasons":[],"caps_applied":[],"effective_cadence":"CURRENT","cadence":{"phase_gates":"selection","phase0_baseline":"local-full","final_qa":"local-full"},"reason":"TIER_CONFIG_MISSING"},{"suite":"pytest","seconds":null,"measured_tier":"none","diagnostic_required":false,"diagnostic":"not-run","diagnostic_reasons":[],"caps_applied":[],"effective_cadence":"CURRENT","cadence":{"phase_gates":"selection","phase0_baseline":"local-full","final_qa":"local-full"},"reason":"TIER_CONFIG_MISSING"}]}
resolve_exit=3
