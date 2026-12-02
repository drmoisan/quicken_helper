# Research: Coverage Threshold Increase (Issue #32)

- Issue: #32
- Branch: `feature/coverage-threshold-increase-32`
- Feature folder: `.dev/active/0032-coverage-threshold-increase/`
- Research date: 2026-12-02
- Measurement source: `artifacts/python/coverage.json` (coverage.py 7.10.6, meta timestamp 2026-12-02T14:49:40) and `artifacts/python/lcov.info` from the same run (same tree as `main` at 8d65ec9, as stated by the orchestrator). Both files are gitignored local artifacts; the orchestrator confirms the tree identity.

## Summary and Recommendation

- The 85% line and 75% branch targets are reachable with unit tests only, without any Tk widget test and without any production-code change.
- Non-GUI modules alone (Phases 1 to 5 below) are projected to reach 3825 of 4376 lines (87.41%) and 1071 of 1354 branches (79.10%), which clears the 86% / 76% margin targets (3764 lines, 1030 branches) by 61 lines and 41 branches.
- Adding the pure-logic GUI-package modules `helpers.py`, `tk_protocols.py`, `csv_profiles.py`, `category_popout.py`, and the lazy `App` accessor of `gui_viewers/__init__.py` (Phase 6) raises the projection to 4019 lines (91.84%) and 1191 branches (87.96%), which tolerates a shortfall of about 40% of the estimated gains.
- Recommended set: Phases 1 to 6. `gui_viewers/utils.py` (unimported module) and `gui_viewers/scaling.py` (platform-bound) are optional and not in the recommended set; widget modules (`convert_tab.py`, `merge_tab.py`, `app.py`, `probe_tab.py`) receive no new tests.
- Threshold change: one raise, in the final phase, from 64% / 44% to `- Line coverage >= 85%` and `- Branch coverage >= 75%` with no interim label, backed by the final-QA full coverage run. Intermediate raises are not recommended, because phase gates run test selections only (`## Test Cadence (Mandatory)`), so no repo-wide coverage figure exists between the `Phase 0 baseline` and the final QA loop. The CI step `Enforce Python coverage thresholds` reads `CLAUDE.md` and needs no edit.

## Current State Analysis

### Measured totals (verified)

| Metric | Covered | Total | Percent | 85%/75% need | +1 pp need (86%/76%) |
|---|---|---|---|---|---|
| Lines | 3403 | 4376 | 77.77% | 3720 (+317) | 3764 (+361) |
| Branches | 792 | 1354 | 58.49% | 1016 (+224) | 1030 (+238) |

- `totals.percent_covered` in `coverage.json` is 73.21, the combined line-and-branch figure ((3403 + 792) / (4376 + 1354)). The CI step computes the two metrics separately from `covered_lines / num_statements` and `covered_branches / num_branches` (`.github/workflows/ci.yml`, step `Enforce Python coverage thresholds`), so 77.77% and 58.49% are the governing figures.
- Denominators do not change when only tests are added. Any production deletion changes them (see Decision D1).
- `totals.excluded_lines` is 251. `pyproject.toml` `[tool.coverage.run]` has no `exclude_lines` or `omit`; the exclusions come from coverage.py default patterns (observed on `if TYPE_CHECKING:` blocks, for example `data_model/excel/excel_transaction.py` lines 116-120 and the commented line 86) and from one `# pragma: no cover` at `quicken_helper/gui_viewers/category_popout.py` line 12.

### Per-file gaps (verified from `lcov.info` LF/LH/BRF/BRH; agrees with the orchestrator's list)

| Module | Missed lines | Missed branches |
|---|---|---|
| gui_viewers/helpers.py | 122 | 74 |
| gui_viewers/utils.py | 98 | 46 |
| gui_viewers/scaling.py | 88 | 29 |
| gui_viewers/convert_tab.py | 59 | 28 |
| gui_viewers/merge_tab.py | 54 | 23 |
| utilities/core_util.py | 51 | 34 |
| data_model/q_wrapper/q_transaction.py | 48 | 31 |
| legacy/qdx_probe.py | 48 | 30 |
| utilities/converters_scalar.py | 42 | 19 |
| data_model/q_wrapper/q_file.py | 41 | 17 |
| controllers/match_excel.py | 40 | 21 |
| gui_viewers/tk_protocols.py | 38 | 34 |
| data_model/excel/excel_transaction.py | 33 | 25 |
| data_model/q_wrapper/q_security.py | 30 | 27 |
| controllers/match_session.py | 23 | 17 |
| gui_viewers/csv_profiles.py | 22 | 4 |
| data_model/excel/excel_split.py | 21 | 16 |
| legacy/qif_writer.py | 15 | 19 |
| data_model/qif_parsers_emitters/qif_file_parser_emitter.py | 15 | 16 |
| gui_viewers/category_popout.py | 14 | 11 |
| data_model/q_wrapper/q_split.py | 11 | 10 |
| data_model/q_wrapper/q_tag.py | 9 | 5 |
| gui_viewers/app.py | 7 | 1 |
| data_model/interfaces/enum_cleared_status.py | 6 | 5 |
| controllers/io_service.py | 5 | 2 |
| controllers/qif_loader.py | 5 | 0 |
| data_model/q_wrapper/q_account.py | 4 | 2 |
| data_model/q_wrapper/q_category.py | 4 | 2 |
| data_model/q_wrapper/qif_header.py | 4 | 2 |
| controllers/category_match_session.py | 3 | 4 |
| utilities/converters_collection.py | 3 | 1 |
| controllers/transaction_compare.py | 2 | 2 |
| controllers/match_helpers.py | 2 | 0 |
| legacy/qfx_to_txns.py | 2 | 3 |
| gui_viewers/__init__.py | 2 | 1 |
| utilities/data_conversion.py | 1 | 0 |
| utilities/excel_io.py | 1 | 1 |
| Sum | 973 | 562 |

All other measured modules are fully covered. GUI-package total: 504 missed lines, 251 missed branches; non-GUI total: 469 missed lines, 311 missed branches.

## Research Question 1: Classification of Missing Lines

Classes: P = pure logic testable in memory; S = I/O boundary testable through an existing seam or `monkeypatch`; F = platform-bound, testable through injected fakes; D = dead or unreachable through the public API; W = Tk widget code (out of scope).

### data_model

- `q_wrapper/q_transaction.py` (48/31): P. `is_valid` (65), `splits_exist` (75), `__eq__` (82-84, including the `NotImplemented` return for a non-`ITransaction`), `__hash__` (98), the full `__lt__` tie-break chain (118, 123-143), the security block of `emit_qif` (172), and `to_dict` (229-262). No dead lines. `to_dict` with a non-default account raises (Finding F2), so tests use the default account or assert the raise.
- `q_wrapper/q_security.py` (30/27): P. `__eq__` `NotImplemented` (26), `__lt__` chain (48-66), `to_dict` (72-82).
- `q_wrapper/q_file.py` (41/17): P. `_emit_qif_text` fallbacks reached through the public `emit_section` with stub items: missing method (54), `inspect.signature` failure (58-66; a callable whose `__signature__` attribute is not a `Signature` raises `TypeError`), positional and no-argument calls (77-86), the `out=` buffer retries (89-99, 104-115), and no emitter (118); `emit_qif` accounts/transactions sections (178, 182); `to_dict` (188-195). Estimate 39/16 (two broad `except Exception` exits are exercised only by deliberately raising stubs).
- `q_wrapper/q_split.py` (11/10), `q_tag.py` (9/5), `q_account.py` (4/2), `q_category.py` (4/2), `qif_header.py` (4/2): P. Comparison `NotImplemented` returns, `__lt__` branches, `__hash__`, `to_dict` (`QAccount.to_dict` raises `NotImplementedError` by design, line 66).
- `interfaces/enum_cleared_status.py` (6/5): P. `__eq__`/`__lt__` with non-enum operands and each ordering branch, `to_dict`.
- `excel/excel_transaction.py` (33/25): P. `ExcelTransaction.__hash__` (100), empty-group `ValueError` (145), single-row path `build_transaction_no_splits` (147, 158-187), `extract_decimal_max_from_rows` (205-208), memo/rationale split branches (240), security aggregation (250, 269-274), `map_security_attributes` (279-284).
- `excel/excel_split.py` (21/16): P. `to_dict`, `emit_qif` raising `NotImplementedError`, `__eq__`, `__hash__`, `__lt__` chain.
- `qif_parsers_emitters/qif_file_parser_emitter.py` (15/16): P through the public `parse` entry with QIF text: empty input header classification (239), malformed `!Account` group (415), unparseable account (420), empty group header/body warnings (436-453), account section (573). Lines 536, 537, 540 are likely unreachable: `from_dict(QTag, security_data)` ignores unknown keys and does not raise (Finding F3). Several `mapping` falsy branches (298→288, 358→346, 385→375, 497→485, 501→485, 515→485) depend on field-map entries with empty values and are unverified. Estimate 11/10.

### utilities

- `core_util.py` (51/34): P for 33 lines / 26 branches through `convert_value` and `from_dict`: union with `NoneType` first (92) and total failure (97), dataclass value that is not a mapping (151), enum name lookup failure (199-202), `Annotated` unwrapping (224-232), string aliases (236-246), un-normalizable type (256), protocol paths with a registered implementation (321-341; `protocol_implementation` is a module-global dict, mutate it only through `monkeypatch.setitem`), fallback construction failure (371-374), `from_dict` with a non-type target (406), non-string-keyed mapping (415).
  - D (18 lines / 8 branches): the `dict[K, V]` block (353→354, 354-362) is unreachable because `dict` is a key of `COLLECTION_CONVERTERS` (`converters_collection.py` line 240), so step 3 returns first; `_coerce_mapping_like` (264-282) has its only caller in that block; line 143 (`_convert_dataclass_instance` with a non-dataclass) has its only caller behind an `is_dataclass` check (line 308).
- `converters_scalar.py` (42/19): P for 35 lines / 13 branches: `to_decimal` invalid decimal text (118-119; for example `"1.2.3"`), `_apply_decimal_sep(None)` and the auto-detect path through the public `clean_number_like_string(value)` with the default `decimal_char` (163, 183-198), `_to_int` with `_ALLOW_BOOL_TO_INT` patched to `False` through `monkeypatch.setattr` (212), non-integer string (226-227), ISO text with `T` that does not parse (310-311), the D/M/Y heuristic (333-354, for example `"31/12/2024"` and `"13/13/2024"`), Excel serial overflow (366-367, a 400-digit string gives `inf`), Excel serial below 60 (372→374).
  - D (7 lines / 6 branches): line 147 (a leading `+` is removed by `_NON_DIGIT_KEEP_SEP` first), lines 338, 339, 342 (`_DATE_RE_01` already requires a separator), line 369 (the regex admits no minus sign), lines 381-382 (`float` of a `\d+(\.\d+)?` string cannot raise `ValueError`).
- `converters_collection.py` (3/1), `data_conversion.py` (1/0), `excel_io.py` (1/1): P/S. Tuple without type args (140), non-iterable dict source (177-178), `as_transaction` (11), `read_excel_df` re-raise with `pd.read_excel` patched (30). Estimate 5/2.

### controllers

- `match_excel.py` (40/21): S/P. `build_session_from_paths` (115-117) and `run_excel_qif_merge` (140-147) with `read_excel_df` and `load_transactions_protocol` patched at `quicken_helper.controllers.match_excel` to return an in-memory `pandas.DataFrame` and a transaction list; `load_excel_rows` `datetime`/string date branches (195, 199); `groups_to_excel_transactions`/`make_session` (266, 281-289); missing column in `extract_excel_categories` (355); split amount conversion failure (428-429); `apply_excel_splits` (500-512); `emit_qif_transactions` (523-541) with stub objects and `io.StringIO`. No dead lines (see Finding F4 on `emit_qif_transactions`).
- `match_session.py` (23/17): P/S. `_is_transaction` false (69), `_ensure_transaction` conversion failure and fallbacks (93-102) through the module alias `convert_value` (line 141, documented as retained for monkeypatching), `_sort_key_for_match` feature-type branches (114-135) through `nonmatch_reason` with `compare_txn` patched in the module to return string or non-numeric features, `nonmatch_reason` skip of matched candidates (352), `_assert_index` errors (381, 384, 386).
- Small: `category_match_session.py` (3/4), `io_service.py` (5/2: `_normalize_txn` `ITransaction` and dataclass paths, `write_csv` generic failure wrapped in `OSError`), `qif_loader.py` (5/0: `parse_qif_unified_protocol` with `open_for_read` patched in `quicken_helper.controllers.qif_loader` to return `io.StringIO`), `transaction_compare.py` (2/2), `match_helpers.py` (2/0). `io_service.py` and `qif_loader.py` were read and are counted in full (10/2); the three modules not read line by line (`category_match_session.py`, `transaction_compare.py`, `match_helpers.py`, 7/6 missed) are counted conservatively as 4/4. Estimate 14/6.

### legacy

- `qdx_probe.py` (48/30): P/S. `entropy(b"")` (110), trailing ASCII string (137), UTF-16 dedup branches (156-159), raw DEFLATE success (194), ZIP container path (261-273) with an in-memory archive built by `zipfile.ZipFile(io.BytesIO())`, GZIP header (277), more than 25 strings (284-286, 290-292), CLI `main` (343-367) with `sys.argv` patched, `Path.exists` and `run_probe` patched, output read through `capsys`.
  - D (7 lines / 1 branch): `zipfile` import failure (33-34), `decode(..., errors="ignore")` cannot raise (171-172, 203-204), `__main__` guard (371, branch 370→371). Branch 163→return is reachable only with contrived input; estimate 40/27.
- `qif_writer.py` (15/19): P. `write_qif` with `to_dict` objects, dataclass instances, unsupported records, and `ensure_parent=False` (176→182, 443-449), `legacy_write` field branches and the non-string address sequence including the failing iterable (546-550). `legacy_write` takes a `TextIO`, so it is tested with `io.StringIO`; `write_qif` needs `open` patched in `quicken_helper.legacy.qif_writer` to return a non-closing `io.StringIO`.
  - D (4 lines / 4 branches): line 142 and branch 141→142 (`_emit_multiline_field` is only called with a non-empty memo), line 183 and branch 182→183 (no caller passes `binary=True`), lines 186 and 188 and their branches (`newline` and `encoding` are keyword-only parameters, so `kwargs` never contains them). Estimate 11/15.
- `qfx_to_txns.py` (2/3): not read line by line; estimate 1/1.

### gui_viewers

- `helpers.py` (122/74): P. `parse_date_maybe` (curly-quote retry), `filter_date_range`, `local_filter_by_payee` (all six modes, smart case for glob), `apply_multi_payee_filters` (`any` and `all`; the local fallback at 164 needs `monkeypatch.delattr` of `filter_by_payee` on `quicken_helper.legacy.qif_writer` as imported in `helpers`), `set_text` with a recording stub (including the swallowed exception), `fmt_txn`, `fmt_excel_row`, `decode_best_effort` (binary, control-heavy, UTF-16 odd length). Estimate 118/70.
- `tk_protocols.py` (38/34): P. `pack_widget` and `grid_widget` with a recording stub widget; one test per option plus the empty call covers all 34 branches.
- `csv_profiles.py` (22/4): S. Both writers through a fake path object whose `open()` returns a non-closing `io.StringIO`, passed as `cast("Path", fake)`; no global patch is needed.
- `category_popout.py` (14/11): P. `_coerce_txn_dict` through `compute_category_sets` with dicts, `to_dict` objects (dict and non-dict results), and split objects; `mex is None` (70) through `monkeypatch.setattr(cp, "mex", None)`.
- `__init__.py` (2/1): S. Lazy `App` attribute with `sys.modules["quicken_helper.gui_viewers.app"]` replaced by a stub module through `monkeypatch.setitem`, and the `AttributeError` branch.
- `utils.py` (98/46): P/S but D at module level: no production module imports it (search of `*.py` for `gui_viewers.utils`, `from .utils`, and `\butils\b`; only `tests/test_import_side_effects.py`-style package imports execute its 14 definition lines). It duplicates `helpers.py` and `csv_profiles.py`. See Decision D1.
- `scaling.py` (88/29): F. The Windows, macOS, and Linux branches can be driven on any host by patching `sys.platform`, inserting fake `ctypes`, `winreg`, and `AppKit` modules through `monkeypatch.setitem(sys.modules, ...)`, setting `GDK_SCALE`/`GDK_DPI_SCALE`/`QT_SCALE_FACTOR` through `monkeypatch.setenv`/`delenv`, and passing a fake root with a stub `tkinter.font` module. Estimate 84/27. Optional; not in the recommended set because the module is GUI support code scheduled for replacement and the target is met without it.
- `convert_tab.py` (59/28), `merge_tab.py` (54/23), `app.py` (7/1; line 172 is a `__main__` guard): W. Out of scope; `tests/gui_viewers/test_merge_tab.py` (1201 lines, baselined) and `tests/gui_viewers/test_convert_tab.py` (730 lines) must not grow.

## Research Question 2: Prioritized Module List and Projection

Estimates exclude every line and branch classified D above and round down where a path is unverified.

| Phase | Module | Est. lines | Est. branches |
|---|---|---|---|
| P1 | q_wrapper/q_transaction.py | 48 | 31 |
| P1 | q_wrapper/q_security.py | 30 | 27 |
| P1 | q_wrapper/q_file.py | 39 | 16 |
| P1 | q_wrapper/q_split.py | 11 | 10 |
| P1 | q_wrapper/q_tag.py | 9 | 5 |
| P1 | q_wrapper/q_account.py, q_category.py, qif_header.py | 12 | 6 |
| P1 | interfaces/enum_cleared_status.py | 6 | 5 |
| P2 | excel/excel_transaction.py | 33 | 25 |
| P2 | excel/excel_split.py | 21 | 16 |
| P2 | qif_parsers_emitters/qif_file_parser_emitter.py | 11 | 10 |
| P3 | utilities/core_util.py | 33 | 26 |
| P3 | utilities/converters_scalar.py | 35 | 13 |
| P3 | converters_collection.py, data_conversion.py, excel_io.py | 5 | 2 |
| P4 | controllers/match_excel.py | 40 | 21 |
| P4 | controllers/match_session.py | 23 | 17 |
| P4 | io_service.py, qif_loader.py, category_match_session.py, transaction_compare.py, match_helpers.py | 14 | 6 |
| P5 | legacy/qdx_probe.py | 40 | 27 |
| P5 | legacy/qif_writer.py | 11 | 15 |
| P5 | legacy/qfx_to_txns.py | 1 | 1 |
| P6 | gui_viewers/helpers.py | 118 | 70 |
| P6 | gui_viewers/tk_protocols.py | 38 | 34 |
| P6 | gui_viewers/csv_profiles.py | 22 | 4 |
| P6 | gui_viewers/category_popout.py | 14 | 11 |
| P6 | gui_viewers/__init__.py | 2 | 1 |
| Optional | gui_viewers/scaling.py | 84 | 27 |
| Optional (D1) | gui_viewers/utils.py | 96 | 44 |

Cumulative projection (denominators 4376 lines, 1354 branches):

| After phase | Covered lines | Line % | Covered branches | Branch % |
|---|---|---|---|---|
| Phase 0 (measured) | 3403 | 77.77% | 792 | 58.49% |
| P1 data_model/q_wrapper + interfaces (+155 / +100) | 3558 | 81.31% | 892 | 65.88% |
| P2 data_model/excel + parsers (+65 / +51) | 3623 | 82.79% | 943 | 69.65% |
| P3 utilities (+73 / +41) | 3696 | 84.46% | 984 | 72.67% |
| P4 controllers (+77 / +44) | 3773 | 86.22% | 1028 | 75.92% |
| P5 legacy (+52 / +43) | 3825 | 87.41% | 1071 | 79.10% |
| P6 gui_viewers pure logic (+194 / +120) | 4019 | 91.84% | 1191 | 87.96% |

- Non-GUI only (P1-P5): 87.41% / 79.10%, 61 lines and 41 branches above the 86% / 76% margin targets. The target is reachable without widget tests and without GUI-package tests.
- Recommended (P1-P6): 91.84% / 87.96%, 255 lines and 161 branches above the margin targets. The margin target still holds if only 59% of the estimated line gain (361 of 616) and 60% of the estimated branch gain (238 of 399) materialize.
- Ceiling with the optional modules: about 4199 lines (95.96%) and 1262 branches (93.21%). No intermediate threshold is needed for reachability; see Question 6 for the single-raise recommendation.

## Research Question 3: Test Patterns, Dependencies, and File Placement

- Runner and layout: `pytest` with `testpaths = ["tests"]`; no `conftest.py` and no `__init__.py` anywhere under `tests/` (verified by glob), so pytest uses the default rootdir-based import mode. New test file basenames must be unique across the whole `tests/` tree; a duplicate basename fails collection with an import-file-mismatch error. Helper modules are imported by basename (`from headless_tk import ...` in `tests/gui_viewers/test_merge_tab_actions.py`).
- Property-based testing: `hypothesis` is not a dependency (absent from `pyproject.toml` and `poetry.lock`; `pytest-cov` and `pytest-xdist` are present). Use `pytest.mark.parametrize` boundary matrices; do not add `hypothesis`.
- Typing: Pyright strict covers `tests/` (the `exclude` list in `pyproject.toml` does not exclude it). Existing tests use `# type: ignore[reportPrivateUsage]` for private access (for example `tests/controllers/test_match_excel.py` line 106); that suppression is not a pre-authorized pattern in `.claude/rules/python-suppressions.md`. New tests reach every counted line through public functions or documented module seams, which is why private-only paths are classified D.
- Helpers available: `tests/gui_viewers/headless_tk.py` (Tk stubs, `MessageBoxRecorder`, `FileDialogStub`, `import_with_headless_tk`), `tests/memory_filesystem.py` (`MemFS`, currently unused; patching `Path.open` with its bound method `open_path` needs a wrapper lambda that passes the path, so a fake path object passed with `cast` is simpler).
- Existing file sizes that constrain placement (logical lines, from a line-count search): `tests/utilities/test_converters_scalar.py` 798 (two lines below the 800 hard limit; must not grow), `tests/utilities/test_converters_collection.py` 532, `tests/controllers/test_io_service.py` 508, `tests/legacy/test_qif_writer.py` 443, `tests/gui_viewers/test_merge_tab_actions.py` 469.

Proposed new test files (each planned below 500 lines; basenames verified unique against the current tree):

| Production module | New test file |
|---|---|
| q_transaction.py | `tests/data_model/q_wrapper/test_qif_transaction_ordering.py` |
| q_security.py | `tests/data_model/q_wrapper/test_qif_security_ordering.py` |
| q_file.py | `tests/data_model/q_wrapper/test_qif_file_emit_fallbacks.py` |
| q_split.py, q_tag.py, q_account.py, q_category.py, qif_header.py | `tests/data_model/q_wrapper/test_qif_value_object_ordering.py` |
| enum_cleared_status.py | `tests/data_model/interfaces/test_enum_cleared_status.py` |
| excel_transaction.py | `tests/data_model/excel/test_excel_transaction.py` (new folder mirroring the package) |
| excel_split.py | `tests/data_model/excel/test_excel_split.py` |
| qif_file_parser_emitter.py | `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py` |
| core_util.py | `tests/utilities/test_core_util_convert_value.py` |
| converters_scalar.py | `tests/utilities/test_converters_scalar_edges.py` |
| converters_collection.py, data_conversion.py, excel_io.py | `tests/utilities/test_converters_collection_edges.py`, `tests/utilities/test_data_conversion.py`, `tests/utilities/test_excel_io.py` |
| match_excel.py | `tests/controllers/test_match_excel_workflows.py` |
| match_session.py | `tests/controllers/test_match_session_internals.py` |
| io_service.py, qif_loader.py | `tests/controllers/test_io_service_errors.py`; extend `tests/controllers/test_qif_loader_protocol.py` (244 lines) |
| category_match_session.py, transaction_compare.py, match_helpers.py | extend the existing files (255, 119, 187 lines) |
| qdx_probe.py | `tests/legacy/test_qdx_probe_cli.py` |
| qif_writer.py | `tests/legacy/test_qif_writer_legacy_write.py` |
| qfx_to_txns.py | extend `tests/legacy/test_qfx_to_txn.py` (323 lines) |
| helpers.py | `tests/gui_viewers/test_helpers.py` (may split into `test_helpers_filters.py` and `test_helpers_formatting.py` if above 500) |
| tk_protocols.py | `tests/gui_viewers/test_tk_protocols.py` |
| csv_profiles.py | `tests/gui_viewers/test_csv_profiles.py` |
| category_popout.py | extend `tests/gui_viewers/test_category_popout.py` (91 lines) |
| gui_viewers/__init__.py | `tests/gui_viewers/test_gui_viewers_package.py` |

## Research Question 4: Policy Constraints for the New Tests

- No temporary files and no real filesystem: CSV and QIF writers receive `io.StringIO` through a fake path object or a patched module-level `open`; `qdx_probe.main` gets `Path.exists` patched; no `tmp_path`, `tempfile`, or `mkdir`.
- No subprocess, network, or real OS API: `scaling.py` (if taken) uses injected fake modules only.
- Determinism: avoid assertions on the order of `extract_string_field_from_rows` output for more than one distinct value (Finding F5); `to_datetime` timestamp paths are already covered and are not re-tested with local-time assertions.
- Isolation: every module-global change goes through `monkeypatch` (`protocol_implementation` via `setitem`, `_ALLOW_BOOL_TO_INT`, `convert_value`, `compare_txn`, `read_excel_df`, `load_transactions_protocol`, `open_for_read`, `mex`, `sys.argv`, `sys.modules`, environment variables).
- Behavior assertions: each test asserts a returned value, raised exception type and message fragment, written text, or recorded stub call; tests that only execute lines are not acceptable.
- No coverage exclusions: no `omit`, `exclude_lines`, or `# pragma: no cover` may be added. The existing pragma at `quicken_helper/gui_viewers/category_popout.py` line 12 is reported (Finding F12) and is not changed here.
- No production change is required for any counted line.

## Research Question 5: Production Defects Suggested by the Missing Branches

These are findings from code reading; none was executed. Fixes are out of scope; no test in the plan requires a fix, and tests assert current behavior only where it is not defective, or are written so they do not lock in a defect.

- F1 (likely defect): `QTransaction.splits` defaults to the shared non-empty sentinel `_MISSING_SPLITS`, and `emit_category` (`q_transaction.py` line 152) and `emit_qif` (line 219) test truthiness instead of `splits_exist()`. A transaction without explicit splits emits `L--Split--` and a sentinel split line. `_parse_transaction_entry` sets `splits` only when splits exist, so parsed non-split transactions are affected on re-emit. The existing test passes `splits=[]` to avoid this (`tests/data_model/q_wrapper/test_qif_transaction.py` line 51). The sentinel list is also shared mutable state across instances.
- F2 (defect): `QTransaction.to_dict` calls `to_dict()` on any `IToDict` field that differs from its default; `QAccount.to_dict` raises `NotImplementedError` (`q_account.py` line 66), so `to_dict` raises for every transaction with a non-default account. `splits` is serialized with `str(list)`. `io_service._normalize_txn` routes `ITransaction` objects through this method.
- F3 (defect): investment security fields are parsed into `QTag` and stored under the key `_security` (`qif_file_parser_emitter.py` line 535), which is not a `QTransaction` field; `from_dict` ignores it, so the security data is discarded. The exception path (536-540) is likely unreachable.
- F4 (defect, no callers): `match_excel.emit_qif_transactions` calls `emit_qif(out)`, which for `QTransaction` binds `out` to `with_account` and discards the returned string, so nothing is written.
- F5 (determinism defect): `excel_transaction.extract_string_field_from_rows` joins a `set` of strings; for more than one distinct value the order depends on the string hash seed and differs between processes.
- F6 (defect): `core_util.from_dict` with a dataclass target and a non-mapping source raises `AttributeError` while formatting its `TypeError` message (`src.keys()` on line 417).
- F7 (dead code): the `dict[K, V]` branch of `convert_value` and `_coerce_mapping_like` (`core_util.py` lines 259-284, 353-365) are unreachable.
- F8 (performance): `helpers.apply_multi_payee_filters.run_filter` re-evaluates `mod.filter_by_payee(...)` once per element inside the comprehension (quadratic) and selects by equality membership.
- F9 (semantics, medium confidence): `ExcelTransaction` is a `@dataclass` subclass that does not define `__eq__`, so the decorator generates a field-wise `__eq__` that replaces the inherited `QTransaction.__eq__` and compares all fields, including `rationale`, `cleared`, and `security`.
- F10 (dead module): `gui_viewers/utils.py` is imported by no production module and duplicates `helpers.py` and `csv_profiles.py`.
- F11 (test determinism): `tests/gui_viewers/test_app.py` `test_app_init_builds_tabs` constructs `App`, which calls the real `detect_system_font_scale()`; on Windows this calls `ctypes.windll.user32.GetDpiForSystem`, so `scaling.py` lines 26-33 are covered by a host-dependent OS call.
- F12 (policy): `# pragma: no cover` at `gui_viewers/category_popout.py` line 12.
- F13 (dead code): `qif_writer._open_for_write` binary branch and the `kwargs` checks for `newline` and `encoding`; `_emit_multiline_field` empty-value guard.
- F14 (dead code): `converters_scalar.py` lines 147, 338-342, 369, 381-382.
- F15 (stale reference): `CLAUDE.md` line 14 cites `.dev/potential/2026-12-02-coverage-threshold-increase.md`, which this branch moves to `.dev/potential/promoted/2026-12-02-coverage-threshold-increase.md`.

## Research Question 6: Threshold Statement

Replace the body of `## Coverage Thresholds` in `CLAUDE.md` (lines 9-14) with:

```markdown
These thresholds govern every Python coverage gate in this repository, including the CI step `Enforce Python coverage thresholds`.

- Line coverage >= 85%
- Branch coverage >= 75%

These figures are the harness defaults. Issue #32 raised them from the interim 64% and 44%; the supporting run is the final-QA coverage evidence under `.dev/active/0032-coverage-threshold-increase/evidence/qa-gates/`. Thresholds are never met by excluding production files from measurement, and changed lines must not lose coverage.
```

- The two threshold lines match the CI regex `^- {metric} coverage >= (\d+(?:\.\d+)?)%` at line start; the `(interim ...)` suffix and the stale potential-entry reference are removed.
- `.github/workflows/ci.yml` needs no edit; it holds no copy of the figures. The issue and spec text that says the CI step is edited should be corrected in `spec.md` acceptance criteria.
- `docs/developer-tooling.md` and `docs/README.md` refer to `CLAUDE.md` and state no figures; no edit is needed.
- `.dev/potential/promoted/2026-12-02-coverage-threshold-increase.md` is a historical record of the promotion and keeps the old figures as the problem statement; no edit is needed.
- Agent memory files restate 64% / 44% (`.claude/agent-memory/task-researcher/project_coverage_branch_margin.md`, `.claude/agent-memory/task-researcher/MEMORY.md`, `.claude/agent-memory/feature-review/project_legacy_modified_file_findings.md`); they become stale after the raise and should be updated by their owning agents.
- Effect on later work: the per-changed-file gate applies the new thresholds to every changed production file. Files currently below 85% / 75% (for example `convert_tab.py` 75.0% lines / 51.7% branches, `scaling.py` 29.0% / 14.7%, `merge_tab.py` 89.0% / 80.5% passes) will need tests in any later feature that modifies them.
- Single raise rationale: intermediate raises cannot be backed by a full coverage run inside this plan, because phase gates run test selections only; the issue's acceptance criterion "Each intermediate threshold raise is backed by a recorded coverage run" is satisfied by having no intermediate raise.

## Research Question 7: Suggested Phase Structure

Each phase adds test files only; the unit stage of each phase gate runs the union of the phase's task test selections. Per-file coverage for task checks uses `--cov=<dotted.module> --cov-branch --cov-report=json:<path>` (dotted form; branch figures from the JSON report).

- Phase 0: baseline. Static baselines (Black, Ruff, Pyright) and one `Phase 0 baseline` full pytest run with coverage through `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing`, recorded under `<FEATURE>/evidence/baseline/`. Expected 562 passed, 77.77% / 58.49%.
- Phase 1: `data_model/q_wrapper` and `data_model/interfaces`. Selection: the five new `tests/data_model/q_wrapper/test_qif_*_ordering.py`/`test_qif_file_emit_fallbacks.py` files and `tests/data_model/interfaces/test_enum_cleared_status.py`.
- Phase 2: `data_model/excel` and `data_model/qif_parsers_emitters`. Selection: `tests/data_model/excel/`, `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py`.
- Phase 3: `utilities`. Selection: the four new `tests/utilities/` files.
- Phase 4: `controllers`. Selection: the two new controller files plus the extended `test_qif_loader_protocol.py`, `test_category_match_session.py`, `test_txn_compare.py`, `test_match_helpers.py`.
- Phase 5: `legacy`. Selection: `tests/legacy/test_qdx_probe_cli.py`, `tests/legacy/test_qif_writer_legacy_write.py`, extended `tests/legacy/test_qfx_to_txn.py`.
- Phase 6: `gui_viewers` pure logic. Selection: `tests/gui_viewers/test_helpers*.py`, `test_tk_protocols.py`, `test_csv_profiles.py`, `test_category_popout.py`, `test_gui_viewers_package.py`.
- Phase 7: threshold and documents. Edit `CLAUDE.md` `## Coverage Thresholds`; update `spec.md` acceptance wording about the CI step; then the final QA loop: full toolchain, one full pytest coverage run under the launcher, comparison with the `Phase 0 baseline`, evidence under `<FEATURE>/evidence/qa-gates/`, and CI confirmation that `Enforce Python coverage thresholds` reports at least 85% / 75%.

Decision D1 (separate, owner): delete `quicken_helper/gui_viewers/utils.py` (unimported). Deleting it lowers the denominators to 4264 lines and 1308 branches and removes 14 covered lines; it is not required for the target and is not part of the recommended plan. If approved, it is one production deletion in its own task with the projection recomputed.

Decision D2 (separate, owner): remove the `# pragma: no cover` in `category_popout.py`. Removing it adds about two unreachable statements to the denominator; not required for the target.

## Rejected Alternatives

- Headless widget tests for `convert_tab.py` and `merge_tab.py`: high cost for code scheduled for replacement, and the two largest test files are at or above size limits.
- Deleting dead production code to raise percentages: changes production behavior surface and is not needed for the target.
- Staged threshold raises after each phase: no repo-wide coverage run exists at phase gates under the test cadence.

## Numeric Derivation Evidence

- Numeric spec.md acceptance criterion: `CLAUDE.md` states `Line coverage >= 85%` and `Branch coverage >= 75%`; the final full run reports at least 3720 of 4376 covered lines and at least 1016 of 1354 covered branches over 79 measured production modules.
- Complete Family: quicken_helper/**/*.py
- Exhaustive Search Scope: the entire quicken_helper source tree of the repository, every production .py file measured by coverage.py with source = ["quicken_helper"]
- Inclusion Rules: every file under quicken_helper/ with a .py suffix, including empty package __init__.py files that coverage reports with zero statements
- Exclusion Rules: tests/, .venv/, artifacts/, and every path outside quicken_helper/; no file under quicken_helper/ is excluded
- Primary Search Strategy or Query Expression: lcov.info SF: records for quicken_helper/**/*.py read from artifacts/python/lcov.info with the per-record LF, LH, BRF, BRH lines summed (sums 4376, 3403, 1354, 792)
- Primary Member Set: quicken_helper/__init__.py, controllers/__init__.py, controllers/category_match_session.py, controllers/data_session.py, controllers/io_service.py, controllers/match_excel.py, controllers/match_helpers.py, controllers/match_session.py, controllers/qif_loader.py, controllers/transaction_compare.py, data_model/__init__.py, data_model/excel/__init__.py, data_model/excel/excel_row.py, data_model/excel/excel_split.py, data_model/excel/excel_transaction.py, data_model/excel/excel_txn_group.py, data_model/interfaces/__init__.py, data_model/interfaces/enum_cleared_status.py, data_model/interfaces/enum_quicken_file_types.py, data_model/interfaces/enum_quicken_section.py, data_model/interfaces/i_account.py, data_model/interfaces/i_category.py, data_model/interfaces/i_comparable.py, data_model/interfaces/i_equatable.py, data_model/interfaces/i_has_emit_qif.py, data_model/interfaces/i_header.py, data_model/interfaces/i_parser_emitter.py, data_model/interfaces/i_quicken_file.py, data_model/interfaces/i_security.py, data_model/interfaces/i_split.py, data_model/interfaces/i_tag.py, data_model/interfaces/i_to_dict.py, data_model/interfaces/i_transaction.py, data_model/q_wrapper/__init__.py, data_model/q_wrapper/q_account.py, data_model/q_wrapper/q_category.py, data_model/q_wrapper/q_file.py, data_model/q_wrapper/q_security.py, data_model/q_wrapper/q_split.py, data_model/q_wrapper/q_tag.py, data_model/q_wrapper/q_transaction.py, data_model/q_wrapper/qif_code.py, data_model/q_wrapper/qif_codes.py, data_model/q_wrapper/qif_header.py, data_model/qif_parsers_emitters/__init__.py, data_model/qif_parsers_emitters/account_parser_emitter.py, data_model/qif_parsers_emitters/category_parser_emitter.py, data_model/qif_parsers_emitters/header_parser_emitter.py, data_model/qif_parsers_emitters/qif_file_parser_emitter.py, data_model/qif_parsers_emitters/security_parser_emitter.py, data_model/qif_parsers_emitters/split_parser_emitter.py, data_model/qif_parsers_emitters/tag_parser_emitter.py, data_model/qif_parsers_emitters/transaction_parser_emitter.py, gui_viewers/__init__.py, gui_viewers/app.py, gui_viewers/category_popout.py, gui_viewers/convert_tab.py, gui_viewers/csv_profiles.py, gui_viewers/helpers.py, gui_viewers/merge_tab.py, gui_viewers/message_box_api.py, gui_viewers/probe_tab.py, gui_viewers/scaling.py, gui_viewers/tk_protocols.py, gui_viewers/utils.py, legacy/__init__.py, legacy/qdx_probe.py, legacy/qfx_to_txns.py, legacy/qif_item_key.py, legacy/qif_txn_view.py, legacy/qif_writer.py, utilities/__init__.py, utilities/config_logging.py, utilities/converters_collection.py, utilities/converters_scalar.py, utilities/core_util.py, utilities/data_conversion.py, utilities/developer/__init__.py, utilities/excel_io.py
- Primary Count: 79
- Cross-check Search Strategy or Query Expression: coverage.json files keys for quicken_helper/**/*.py matched by the expression "quicken_helper[^"]*\.py": \{"executed_lines" in artifacts/python/coverage.json, with the totals object read separately (covered_lines 3403, num_statements 4376, covered_branches 792, num_branches 1354), and a file glob of quicken_helper/**/*.py over the working tree returning the same paths
- Cross-check Member Set: quicken_helper/__init__.py, controllers/__init__.py, controllers/category_match_session.py, controllers/data_session.py, controllers/io_service.py, controllers/match_excel.py, controllers/match_helpers.py, controllers/match_session.py, controllers/qif_loader.py, controllers/transaction_compare.py, data_model/__init__.py, data_model/excel/__init__.py, data_model/excel/excel_row.py, data_model/excel/excel_split.py, data_model/excel/excel_transaction.py, data_model/excel/excel_txn_group.py, data_model/interfaces/__init__.py, data_model/interfaces/enum_cleared_status.py, data_model/interfaces/enum_quicken_file_types.py, data_model/interfaces/enum_quicken_section.py, data_model/interfaces/i_account.py, data_model/interfaces/i_category.py, data_model/interfaces/i_comparable.py, data_model/interfaces/i_equatable.py, data_model/interfaces/i_has_emit_qif.py, data_model/interfaces/i_header.py, data_model/interfaces/i_parser_emitter.py, data_model/interfaces/i_quicken_file.py, data_model/interfaces/i_security.py, data_model/interfaces/i_split.py, data_model/interfaces/i_tag.py, data_model/interfaces/i_to_dict.py, data_model/interfaces/i_transaction.py, data_model/q_wrapper/__init__.py, data_model/q_wrapper/q_account.py, data_model/q_wrapper/q_category.py, data_model/q_wrapper/q_file.py, data_model/q_wrapper/q_security.py, data_model/q_wrapper/q_split.py, data_model/q_wrapper/q_tag.py, data_model/q_wrapper/q_transaction.py, data_model/q_wrapper/qif_code.py, data_model/q_wrapper/qif_codes.py, data_model/q_wrapper/qif_header.py, data_model/qif_parsers_emitters/__init__.py, data_model/qif_parsers_emitters/account_parser_emitter.py, data_model/qif_parsers_emitters/category_parser_emitter.py, data_model/qif_parsers_emitters/header_parser_emitter.py, data_model/qif_parsers_emitters/qif_file_parser_emitter.py, data_model/qif_parsers_emitters/security_parser_emitter.py, data_model/qif_parsers_emitters/split_parser_emitter.py, data_model/qif_parsers_emitters/tag_parser_emitter.py, data_model/qif_parsers_emitters/transaction_parser_emitter.py, gui_viewers/__init__.py, gui_viewers/app.py, gui_viewers/category_popout.py, gui_viewers/convert_tab.py, gui_viewers/csv_profiles.py, gui_viewers/helpers.py, gui_viewers/merge_tab.py, gui_viewers/message_box_api.py, gui_viewers/probe_tab.py, gui_viewers/scaling.py, gui_viewers/tk_protocols.py, gui_viewers/utils.py, legacy/__init__.py, legacy/qdx_probe.py, legacy/qfx_to_txns.py, legacy/qif_item_key.py, legacy/qif_txn_view.py, legacy/qif_writer.py, utilities/__init__.py, utilities/config_logging.py, utilities/converters_collection.py, utilities/converters_scalar.py, utilities/core_util.py, utilities/data_conversion.py, utilities/developer/__init__.py, utilities/excel_io.py
- Cross-check Count: 79
- Member-set Comparison: the primary and cross-check member sets are identical after normalizing backslashes to forward slashes and dropping the quicken_helper/ prefix (79 equal entries, no extra or missing member); the primary sums equal the cross-check totals for all four metrics (lines 4376/3403, branches 1354/792), so the derived requirements match: ceil(0.85 x 4376) = 3720 lines and ceil(0.75 x 1354) = 1016 branches; ceil(0.86 x 4376) = 3764 and ceil(0.76 x 1354) = 1030 for the 1 percentage point margin.

## Automation Feasibility

- Every step is automatable by the existing agents: test authoring and the toolchain by `atomic-executor` (Black, Ruff, Pyright, the pytest launcher), and the `CLAUDE.md` edit by the executor's Edit tool. No third-party UI, portal, or manual step is involved.
- `CLAUDE.md` is a standing-instruction file. Its edit is within the scope of issue #32, but a permission prompt from the permission system is possible; the orchestrator records it as a known interaction point if the environment prompts. No agent message can grant that permission.
- CI confirmation (`Enforce Python coverage thresholds` on the PR head) needs `gh`, which the orchestrator has and this researcher does not.
- Facts the orchestrator should confirm with `git` before planning: that the local `artifacts/python/coverage.json` was produced from the tree at 8d65ec9 (this researcher cannot run `git show`).
- No human-interaction requirement is identified.

## Pre-Mortem

- Review checklists: a reviewer may flag new tests that only execute lines or that use `# type: ignore[reportPrivateUsage]`; mitigation: every planned test asserts a returned value, raised exception, or written text, and reaches code through public functions or documented module seams only, which is why private-only paths are classified dead rather than tested.
- Coverage: the projected gains are estimates, and the final run may fall short if unverified branches (for example the empty-mapping branches of the parser) prove unreachable; mitigation: the recommended set carries 255 lines and 161 branches of slack above the 86% / 76% margin targets, each phase records per-file JSON coverage in task checks, and the threshold edit happens only after the final full run shows at least 85% / 75%.
- Mirror parity: not applicable; the change touches `CLAUDE.md`, `spec.md`, and new tests under `tests/`, none of which is a mirrored or bundled harness file, and no fact in the execution-environment brief changes.
- File size: new test files could exceed 500 lines (notably `test_helpers.py`), and edits to `tests/utilities/test_converters_scalar.py` (798 lines) would cross the 800-line hard limit; mitigation: the plan places scalar edge cases in a new file, splits `helpers` tests by concern if needed, and forbids growth of `test_merge_tab.py`, `test_convert_tab.py`, and `test_converters_scalar.py`.
- Test isolation: patched module globals (`protocol_implementation`, `_ALLOW_BOOL_TO_INT`, `convert_value`, `compare_txn`, `mex`, `sys.argv`, `sys.modules`) could leak between tests under `pytest -n auto`, and duplicate test basenames break collection because `tests/` has no `__init__.py`; mitigation: all changes go through `monkeypatch`, and each new basename is checked for uniqueness against the tree before creation.
- CI-only behavior: the CI test job runs on Windows and the static job on Linux; a test that depends on host state (real DPI APIs, local time, hash seed ordering) could pass locally and fail in CI; mitigation: no new test calls an OS API, local-time conversion, or asserts set-join order, and `scaling.py` is outside the recommended set.
- Evidence: the threshold raise must be backed by a recorded full coverage run; mitigation: the `Phase 0 baseline` and the final-QA coverage artifacts are written under `.dev/active/0032-coverage-threshold-increase/evidence/baseline/` and `evidence/qa-gates/` with `Timestamp:`, `Command:`, `EXIT_CODE:`, and `Output Summary:` carrying the line and branch totals, and the CI run of `Enforce Python coverage thresholds` is recorded as a cross-check.
