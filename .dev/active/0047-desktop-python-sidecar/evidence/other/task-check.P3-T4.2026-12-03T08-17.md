Timestamp: 2026-12-03T08-17
Command: sh SCRATCH/issue-47-taskcheck.sh quicken_helper.sidecar "tests/sidecar/test_sidecar_contract.py tests/sidecar/test_sidecar_convert_parity.py" <selection below>
EXIT_CODE: 0
Output Summary:
- Changed files (new): tests/sidecar/test_sidecar_contract.py, tests/sidecar/test_sidecar_convert_parity.py.
- Selection rule: files under tests/ matching the dependency tokens (`jsonschema`, `sidecar_harness`) and the sidecar token (`quicken_helper.sidecar`), plus the created test files, plus tests/test_import_side_effects.py. Selection (11 files): every tests/sidecar/test_sidecar_*.py file and tests/test_import_side_effects.py.
- Black check exit 0; Ruff --no-fix exit 0; Pyright exit 0 (0 errors).
- Pytest selection: 286 passed, 0 failed; exit 0. Contract tests: test_every_example_validates (54 examples, each validated against the schema its name selects), test_contract_completeness, test_dispatcher_messages_validate (all 16 methods and both notifications driven through the dispatcher with fakes and InlineExecutor; every response, error, and notification validates), test_each_d4_error_response_validates (all 12 codes produced and validated). Parity tests: test_convert_run_matches_pipeline_text[qif], [flat-csv], test_convert_run_negative_control_differs.
- Informational coverage (`--cov=quicken_helper.sidecar`): all nine sidecar modules 786/786 statements, 138/138 branches.
- First run of this check failed Ruff F401 and Pyright reportUnusedImport (an unused `ConversionRequest` import in the contract test); removed, and the run above is the clean re-run.
- Supplementary probe (SCRATCH/issue_47_negprobe.py, throwaway): four altered examples (number amount, wrong D4 name, extra param, invalid save target in a finished result) each produce one validation error, confirming that the schemas reject invalid messages.
- AC checked: spec S4, S5, S6; user story U3, U6.
