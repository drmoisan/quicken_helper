Timestamp: 2026-12-03T08-18
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/sidecar/test_sidecar_convert_parity.py -v
EXIT_CODE: 0
Output Summary:
- tests/sidecar/test_sidecar_convert_parity.py::test_convert_run_matches_pipeline_text[qif] PASSED
- tests/sidecar/test_sidecar_convert_parity.py::test_convert_run_matches_pipeline_text[flat-csv] PASSED
- tests/sidecar/test_sidecar_convert_parity.py::test_convert_run_negative_control_differs PASSED
- 3 passed, 0 failed.
- Method: the same inline QIF text (served by a patched `qif_loader.open_for_read`) and the same request run through `convert.run` on the dispatcher (production `SidecarServices` defaults except a fake `path_exists`, `TaskRunner(InlineExecutor())`) and through `run_conversion_pipeline` directly; both writers write through a patched `qif_writer._open_for_write` into in-memory streams keyed by path. The two texts are non-empty and equal for QIF output and for flat CSV output (default profile), with a date range applied. The negative control changes `date_from` in the sidecar request only; the texts differ.
- AC: spec S6; user story U6.
