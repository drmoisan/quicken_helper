# AC Checks Fail-Before (Phase 0, issue #26)

Timestamp: 2026-12-02T15-45
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-26-ac-checks.py --all
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 67 PASS, 78 FAIL. At least one FAIL line is printed for each of C1, C2, C4, C5, C6, C7, C8, and C9 (and for C0), so each element can fail. C3 passes before the change because it asserts that the BASE CSV helpers and CRLF/LF tests stay unchanged.

FAIL counts by element: C0 18 (the `tmp_path` token in the six test files, the in-function `ql` import of the loader test, and the not-yet-added names), C1 3, C2 10, C4 2, C5 5, C6 8, C7 7, C8 11, C9 10. C3 0.

Representative FAIL lines:

```text
FAIL C1: loader test parameters ['tmp_path', 'monkeypatch']
FAIL C2: tests/legacy/test_qif_writer.py _capture_qif missing
FAIL C4: tests/legacy/test_qif_to_csv_unit.py test__open_for_write_uses_builtins_open contains parents
FAIL C5: parse_qfx open_for_read calls: 0
FAIL C6: tests/legacy/test_qfx_to_txn.py test_parse_qfx_returns_empty_list_for_empty_text missing
FAIL C7: ensure_dir missing
FAIL C8: test_iter_utf16le_strings_extracts_readable_runs parameters ['tmp_path']
FAIL C9: _mk_qif is not defined
```

The helper holds the plan's `### Task Scope` as a literal table; `--task <id>` evaluates C0 over that row and the task's own element, and `--all` evaluates every element over the union of all rows with the whole-file token rule.
