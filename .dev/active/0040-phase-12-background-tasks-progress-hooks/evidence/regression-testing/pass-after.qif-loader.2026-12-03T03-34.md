# Pass-After — QIF Loader Cancellation Re-Raise (AC-13) [P3-T4]

Timestamp: 2026-12-03T03-34
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/controllers/test_qif_loader_progress.py tests/controllers/test_qif_loader_protocol.py tests/controllers/test_data_session.py tests/gui_viewers/test_merge_tab_actions.py tests/gui_viewers/test_convert_tab.py tests/gui_viewers/test_merge_tab.py tests/test_import_side_effects.py --cov=quicken_helper.controllers.qif_loader --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Output Summary: 70 passed, 0 failed after the `quicken_helper/controllers/qif_loader.py` change. The fail-before node `tests/controllers/test_qif_loader_progress.py::test_load_transactions_with_stats_reraises_operation_cancelled` now passes; the control `test_load_transactions_with_stats_converts_other_errors` still passes. `qif_loader.py` coverage 43/43 lines (no branches).

Fail-before record: `evidence/regression-testing/fail-before.qif-loader.2026-12-03T03-30.md`.

## Change

`load_transactions_with_stats` adds `except OperationCancelledError: raise` before its `except Exception` handler and forwards `progress` and `cancellation` to `parse_qif_unified_protocol`, which passes them to `QifFileParserEmitter(...)`.
