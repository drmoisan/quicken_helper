# Task Check [P1-T2]

Timestamp: 2026-12-03T12-09
Command: black --check, ruff check --no-fix, pyright on the five task files; then env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest <selection> --cov=quicken_helper.controllers.transaction_filters --cov-branch --cov-report=term-missing
EXIT_CODE: 0
Output Summary: Black 5 files would be left unchanged; Ruff All checks passed!; Pyright 0 errors; selection 194 passed, 0 failed; transaction_filters.py 96 statements 0 missed, 48 branches 0 partial (100%). The six copied tests and the three updated test_conversion_pipeline_run.py tests pass (focused confirmation: 32 passed). Neither new file contains the text gui_viewers (grep count 0 and 0).

## Changed Files

- Created `quicken_helper/controllers/transaction_filters.py` (four functions, `TxnDict`, `_DATE_FORMATS`, `__all__` of the four functions; function bodies identical to `quicken_helper/gui_viewers/helpers.py`; docstrings and intent comments added per `.claude/rules/self-explanatory-code-commenting.md`, no logic change).
- Created `tests/controllers/test_transaction_filters.py` (`PAYEE_TXNS`, `payees`, `CountingPayeeFilter`, and the six tests with unchanged assertions; module reference `helpers` replaced by `transaction_filters`). Basename uniqueness checked by Glob `tests/**/test_transaction_filters.py`: no prior file.
- Edited `quicken_helper/controllers/conversion_pipeline.py`: imports `transaction_filters` with the other controllers modules, calls `transaction_filters.filter_date_range` and `transaction_filters.apply_multi_payee_filters` through the module attribute, removed the `gui_viewers` import; module docstring and the two step docstrings updated.
- Edited `tests/controllers/test_conversion_pipeline_run.py`: import; `test_filter_date_range_step_matches_helper` and `test_filter_payees_step_matches_helper` reference the new module; `test_filter_steps_pass_request_options_unchanged` patches `transaction_filters`.
- Edited `tests/controllers/test_conversion_pipeline_properties.py`: import and expected-result helper (`helper_result`) and docstrings.
- `tests/controllers/test_conversion_pipeline.py` unchanged.

Auto-fix during the check: `ruff check --fix --select I` sorted the import block of the two edited test files (I001); the static steps were re-run clean after it.

## Selection

Rule (`### Test Selections`, Python): mirrored test files of the changed production files, every file under `tests/` that a grep finds for `conversion_pipeline` or `transaction_filters`, the test files the task created or edited, and `tests/test_import_side_effects.py`.

- tests/controllers/test_transaction_filters.py
- tests/controllers/test_conversion_pipeline.py
- tests/controllers/test_conversion_pipeline_run.py
- tests/controllers/test_conversion_pipeline_properties.py
- tests/gui_viewers/test_convert_tab_pipeline_parity.py
- tests/sidecar/test_sidecar_context.py
- tests/sidecar/test_sidecar_contract.py
- tests/sidecar/test_sidecar_convert_parity.py
- tests/sidecar/test_sidecar_handlers_session.py
- tests/test_import_side_effects.py
