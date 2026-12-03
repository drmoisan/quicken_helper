# Intentional Test Updates — Issue #40 [P3-T1]

Timestamp: 2026-12-03T03-30
Command: git diff BASE -- tests/controllers/test_data_session.py tests/controllers/test_qif_loader_protocol.py
EXIT_CODE: 0
Output Summary: three test-double signatures widened with `**_kwargs: object`; no assertion, test body, or other line changed (the diff holds exactly three changed lines). `BASE` is `git merge-base origin/main HEAD`.

## Updates

| Test double (file) | Tests that use it | Old signature | New signature | Reason |
|---|---|---|---|---|
| `QifLoaderRecorder.__call__` (`tests/controllers/test_data_session.py`) | every `load_qif` test in the file, for example `tests/controllers/test_data_session.py::test_load_qif_parses_path_and_records_transactions_and_stats` | `(self, path: Path, encoding: str = "utf-8")` | `(self, path: Path, encoding: str = "utf-8", **_kwargs: object)` | replaces `load_transactions_with_stats`, which `DataSession.load_qif` will call with `progress` and `cancellation` ([P3-T5]) |
| `ExcelRecorder.load_excel_rows` (`tests/controllers/test_data_session.py`) | every `load_excel` test in the file, for example `tests/controllers/test_data_session.py::test_load_excel_maps_each_group_and_records_rows_groups_and_txns` | `(self, path: Path)` | `(self, path: Path, **_kwargs: object)` | replaces `mex.load_excel_rows`, which `DataSession.load_excel` will call with `progress` and `cancellation` ([P4-T2]) |
| `fake_parse` in `tests/controllers/test_qif_loader_protocol.py::test_load_transactions_with_stats_returns_stats` | that test | `(path: Path, encoding: str = "utf-8")` | `(path: Path, encoding: str = "utf-8", **_kwargs: object)` | replaces `parse_qif_unified_protocol`, which `load_transactions_with_stats` will call with `progress` and `cancellation` ([P3-T4]) |

## Unchanged doubles

`fake_parse_qif_unified` and the three `lambda p, encoding="utf-8"` stubs in `tests/controllers/test_qif_loader_protocol.py` stay unchanged: they replace `parse_qif_unified_protocol` only under `load_transactions_protocol`, which is not hooked and keeps its call `parse_qif_unified_protocol(path, encoding=encoding)`.
