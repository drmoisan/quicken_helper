Timestamp: 2026-12-03T07-49
Command: sh SCRATCH/issue-47-taskcheck.sh quicken_helper.sidecar.payloads "quicken_helper/sidecar/payloads.py tests/sidecar/test_sidecar_payloads.py" tests/sidecar/test_sidecar_framing.py tests/sidecar/test_sidecar_payloads.py tests/test_import_side_effects.py
EXIT_CODE: 0
Output Summary:
- Changed files (new): quicken_helper/sidecar/payloads.py (491 lines), tests/sidecar/test_sidecar_payloads.py.
- Selection rule: files under tests/ matching the sidecar token `quicken_helper.sidecar` (test_sidecar_framing.py, test_sidecar_payloads.py), plus the created test file, plus tests/test_import_side_effects.py.
- Black check exit 0; Ruff --no-fix exit 0 (All checks passed!); Pyright exit 0 (0 errors).
- Pytest selection: 107 passed, 0 failed; exit 0. One parametrized reader test per method (no-params, handshake, load_qif, load_excel path, convert, min_score, include_reasons, index pair, transaction unpair, threshold, single index, save, task_id), plus serializer tests including test_serialize_sentinel_date_is_null, test_serialize_amounts_are_strings, test_serialize_excel_row_carries_txn_id.
- Informational coverage: quicken_helper/sidecar/payloads.py 178/178 statements, 40/40 branches; no missing line or branch.
- First run of this check failed on a test import (`ExcelSplit` is not re-exported by quicken_helper.data_model.excel); the test now imports it from quicken_helper.data_model.excel.excel_split, and the check above is the clean re-run.
- A first draft of payloads.py was refused by the file-size hook (above 800 lines); the module was rewritten more compactly to 491 lines, within the plan's 500-line limit.
