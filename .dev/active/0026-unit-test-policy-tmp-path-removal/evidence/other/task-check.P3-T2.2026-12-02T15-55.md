# Task Check P3-T2 (issue #26)

Timestamp: 2026-12-02T15-55
Command: SCRATCH/issue-26-task-check.sh P3-T2 tests/legacy/test_qdx_probe.py -- tests/legacy/test_qdx_probe.py (Black --check and Ruff --no-fix over the changed file; Pyright; launcher pytest over the selection; issue-26-ac-checks.py --task P3-T2)
EXIT_CODE: 1
Output Summary: Black `1 file would be left unchanged` (0), Ruff `All checks passed!` (0), Pyright `0 errors, 0 warnings, 0 informations` (0), launcher pytest `20 passed` (0), ac-checks `25 PASS, 2 FAIL` (1). The two FAIL lines are C8 `contains cast(Path` for `test_read_bytes_reads_exact_file_bytes` and `test_count_qif_transactions_counts_caret_lines`. The task's acceptance condition is not met; the task is left unchecked.

- Changed files: `tests/legacy/test_qdx_probe.py`.
- Selection: `tests/legacy/test_qdx_probe.py`. Rule: the changed file is a test file, so the selection is that file.
- Change: adds the recording stub `_StubPath` (its `open` returns `io.BytesIO` or `io.StringIO` and records mode, encoding, and errors; `mkdir`, `write_bytes`, and `write_text` record their arguments or raise a configured `OSError`); adds the eight helper tests; reworks the `read_bytes` and `count_qif_transactions` tests to use the stub (with assertions on the recorded `("rb", None, None)` and `("r", "utf-8", "ignore")`); removes the unused parameter of `test_iter_utf16le_strings_extracts_readable_runs`. `_mk_qif` stays for [P3-T3].
- Cause of the FAIL: the stub is passed as `cast("Path", stub)`. The C8 literal `cast(Path` requires the unquoted form, which the repository Ruff configuration rejects with TC006 (`Add quotes to type expression in typing.cast()`); a copy of this file with the unquoted form, checked under the same configuration, reports 10 TC006 findings (`SCRATCH/issue-26-ruff-probe.sh`). Satisfying C8 would need a `# noqa`, which AC-10 forbids, or a Ruff configuration change, which AC-8 forbids (`pyproject.toml` unchanged).
