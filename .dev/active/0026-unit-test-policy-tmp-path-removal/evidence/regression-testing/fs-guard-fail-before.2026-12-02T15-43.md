# File-System Guard Fail-Before (AC-2, issue #26)

Timestamp: 2026-12-02T15-42
Command: PYTHONPATH=SCRATCH env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest -p issue_26_fs_guard --cov=<selection modules> --cov-branch --cov-report=term-missing <selection files> (three runs: U1, U2, U3)
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Each of the three runs exited 1. The failed tests are exactly the 17 reworked tests of the plan's `### Guarded Tests`; each failure carries the guard message `ISSUE_26_FS_GUARD: real file-system access recorded:` naming at least one recorded call, and no failure carries an assertion error (`E ` line count 0 in each run). No other test failed. This proves the guard detects real file access before the rework.

## Guard

`SCRATCH/issue_26_fs_guard.py` wraps `builtins.open`, `io.open`, `os.open`, `os.mkdir`, `os.makedirs`, `os.remove`, `os.unlink`, `os.rmdir`, and `os.utime` from the start of setup to the end of teardown of each guarded test (matched by file name and function name) and marks the call report failed when any recorder fired. The recorded call targets are host paths under the pytest base temporary directory; they are not reproduced here.

## Runs

| Run | Selection | Exit | Passed | Failed | Guard messages | Assertion errors |
|---|---|---|---|---|---|---|
| U1 | `tests/controllers/test_qif_loader_protocol.py`, `tests/legacy/test_qif_writer.py`, `tests/legacy/test_qif_writer_extra.py`, `tests/legacy/test_qif_to_csv_unit.py` | 1 | 19 | 9 | 9 | 0 |
| U2 | `tests/legacy/test_qfx_to_txn.py` | 1 | 3 | 2 | 2 | 0 |
| U3 | `tests/legacy/test_qdx_probe.py` | 1 | 6 | 6 | 6 | 0 |

## Failed Tests (17)

- U1: `test_load_transactions_with_stats_returns_stats`; `test_write_qif_emits_account_and_type_headers_and_resets_on_account_change`, `test_write_qif_writes_core_fields_memo_address_splits_and_terminator`, `test_write_qif_investment_fields_and_checknum_lines`, `test_write_qif_writes_to_path_with_utf8_encoding`; `test_write_qif_empty_input_produces_empty_output`, `test_write_qif_skips_optional_fields_when_missing`, `test_write_qif_investment_minimal_action_only_skips_missing_security_fields`; `test__open_for_write_uses_builtins_open`.
- U2: `test_parse_qfx_uses_ofxparse_when_available`, `test_parse_qfx_fallback_scans_stmttrn_blocks`.
- U3: `test_read_bytes_reads_exact_file_bytes`, `test_iter_utf16le_strings_extracts_readable_runs`, `test_count_qif_transactions_counts_caret_lines`, `test_run_probe_returns_report_and_no_artifacts_when_out_none`, `test_run_probe_writes_txt_and_artifacts_when_out_is_file`, `test_run_probe_writes_txt_inside_dir_when_out_is_directory`.

## Recorded Call Kinds (occurrences in the run output)

- U1: `os.mkdir` 26, `builtins.open` 8, `io.open` 8, `os.unlink` 9.
- U2: `io.open` 6, `os.mkdir` 4, `os.unlink` 2.
- U3: `io.open` 18, `os.mkdir` 15, `os.unlink` 6.

The `os.mkdir` calls come from the `tmp_path` fixture setup (and, for `test_iter_utf16le_strings_extracts_readable_runs`, only from the unused fixture); the `open` calls come from the test writes and the production reads and writes.
