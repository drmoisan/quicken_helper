# Parity Discrimination (Negative Controls)

Timestamp: 2026-12-03T05-34
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/gui_viewers/test_convert_tab_pipeline_parity.py -rA -p no:cacheprovider
EXIT_CODE: 0
Output Summary: all four negative controls pass. Each control alters exactly one step of the pipeline and asserts that the pipeline text then differs from the real Tk text for the same case. No production file is altered. A pass shows that the parity comparison detects that kind of divergence.

| Control | Case options | Mutation (pipeline side only) | Assertion | Result |
|---|---|---|---|---|
| `test_control_omitted_payee_filter_differs` | `P-FLAT-F` | `build_pipeline` over `conversion_step_registry()` with `("load", "filter_date_range", "write")`, so the payee filter is omitted | the pipeline text differs from the Tk text; the Tk text is non-empty | PASSED |
| `test_control_omitted_date_filter_differs` | `P-FLAT-F` | `build_pipeline` over `conversion_step_registry()` with `("load", "filter_payees", "write")`, so the date filter is omitted | texts differ | PASSED |
| `test_control_wrong_writer_route_differs` | `P-EXP-NF` | `default_conversion_pipeline(writer=...)` with a writer that calls `qif_writer.write_csv_flat` instead of the exploded route | texts differ | PASSED |
| `test_control_altered_loader_differs` | `P-QIF-NF` | `default_conversion_pipeline(loader=...)` with a loader that wraps `load_conversion_transactions` and drops the last record | texts differ | PASSED |

The comparison helper (`assert_control_differs`) is the same comparison path the matrix test uses: `run_tk` and `run_pipeline` over the shared in-memory store.
