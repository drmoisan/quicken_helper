# Parity Node IDs

Timestamp: 2026-12-03T05-34
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/gui_viewers/test_convert_tab_pipeline_parity.py -rA -p no:cacheprovider
EXIT_CODE: 0
Output Summary: 15 passed, 0 failed (11 matrix cases and 4 negative controls). The real `ConvertTab.run_conversion`, run headlessly, and `run_conversion_pipeline` write equal, non-empty text for every case of the spec matrix. Each filtered case keeps fewer records than were loaded and more than zero.

## Matrix (AC-20)

| Node ID | Result |
|---|---|
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_convert_tab_and_pipeline_write_equal_text[P-QIF-NF]` | PASSED |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_convert_tab_and_pipeline_write_equal_text[P-QIF-F]` | PASSED |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_convert_tab_and_pipeline_write_equal_text[P-WIN-NF]` | PASSED |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_convert_tab_and_pipeline_write_equal_text[P-WIN-F]` | PASSED |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_convert_tab_and_pipeline_write_equal_text[P-MAC-NF]` | PASSED |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_convert_tab_and_pipeline_write_equal_text[P-MAC-F]` | PASSED |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_convert_tab_and_pipeline_write_equal_text[P-EXP-NF]` | PASSED |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_convert_tab_and_pipeline_write_equal_text[P-EXP-F]` | PASSED |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_convert_tab_and_pipeline_write_equal_text[P-FLAT-NF]` | PASSED |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_convert_tab_and_pipeline_write_equal_text[P-FLAT-F]` | PASSED |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_convert_tab_and_pipeline_write_equal_text[P-QFX]` | PASSED |

## Negative Controls (AC-20 discrimination)

| Node ID | Result |
|---|---|
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_control_omitted_payee_filter_differs` | PASSED |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_control_omitted_date_filter_differs` | PASSED |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_control_wrong_writer_route_differs` | PASSED |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py::test_control_altered_loader_differs` | PASSED |

## Notes

- The pipeline matched the Tk flow on the first run of every case, so no pipeline fix was needed. No Tk-flow defect was observed.
- The reference-composition fallback was not used: each comparison runs the real `ConvertTab.run_conversion` from the fresh headless module.
