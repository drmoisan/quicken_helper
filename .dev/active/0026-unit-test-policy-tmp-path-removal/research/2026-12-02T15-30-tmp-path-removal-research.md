# Research: Remove `tmp_path` from Six Test Files (Issue #26)

- Issue: #26
- Branch: `feature/unit-test-policy-tmp-path-removal-26`
- Feature folder: `.dev/active/0026-unit-test-policy-tmp-path-removal`
- Sources read: `CLAUDE.md`, `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/rules/python-suppressions.md`, `.claude/skills/execution-environment/SKILL.md`, `.dev/potential/promoted/2026-12-02-unit-test-policy-tmp-path-removal.md`, `.dev/active/0026-unit-test-policy-tmp-path-removal/spec.md`, the six test files, `quicken_helper/legacy/qif_writer.py`, `quicken_helper/legacy/qdx_probe.py`, `quicken_helper/legacy/qfx_to_txns.py`, `quicken_helper/controllers/qif_loader.py`, `quicken_helper/utilities/core_util.py` (lines 51-58), `quicken_helper/controllers/io_service.py`, `quicken_helper/gui_viewers/convert_tab.py`, `quicken_helper/gui_viewers/probe_tab.py`, `pyproject.toml`, `artifacts/python/coverage.json`, `artifacts/python/lcov.info`, `.dev/active/0022-harness-baseline-integration/evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`.
- Timestamp note: this agent has no shell or clock tool; the filename stamp `2026-12-02T15-30` was not read from the host clock. The orchestrator may rename the file if a clock-exact stamp is required.

## Summary of Recommendation

Substitute at the narrowest existing I/O boundary of each unit, and add a boundary helper only where none exists. Applied to the four production modules:

| Module | Existing boundary | Production change |
|---|---|---|
| `quicken_helper/controllers/qif_loader.py` | `open_for_read` imported at line 25 and called at lines 46 and 97 | None. Tests patch `ql.open_for_read`. |
| `quicken_helper/legacy/qif_writer.py` | `_open_for_write` (lines 147-192), the only I/O in the module | None. Tests patch `qw._open_for_write` with a capturing fake (the pattern already used at `tests/legacy/test_qif_writer.py:190-221`). |
| `quicken_helper/legacy/qfx_to_txns.py` | None. `parse_qfx` converts its argument with `Path(path)` (line 49) and calls `p.read_text` (line 50) and `p.open("rb")` (line 59). | Route both reads through `open_for_read` from `quicken_helper.utilities.core_util`, the same helper `qif_loader` uses. Tests patch `qfx.open_for_read`. |
| `quicken_helper/legacy/qdx_probe.py` | `read_bytes(p)` and `count_qif_transactions(qif_path)` call methods on the `Path` they receive (lines 40, 158); `run_probe` calls `qif.exists()` on its argument (line 269). Output paths are derived inside `run_probe` (lines 187-192, 264), so they cannot be replaced by the caller. | Add three public one-line module helpers beside the existing public `read_bytes`: `ensure_dir(path)`, `write_bytes(path, data)`, `write_text(path, text)`, and call them at lines 193, 265, and 280. Reads stay unchanged and are tested with a stub path object. |

Expected production-file count: 2 (`qdx_probe.py`, `qfx_to_txns.py`). No public signature changes; every existing caller remains compatible. No new dependency.

Rejected alternatives (brief):

- Stream-based core functions with path wrappers (for example `write_qif_to_stream`, `parse_qfx_bytes`, `build_probe_report`). Larger diff in three modules, needs parity tests, and the path wrappers still contain real I/O lines that require the same boundary seam to stay covered. It removes no seam requirement.
- An injected `FileSystem` `Protocol` keyword parameter on `run_probe` and `parse_qfx`, with a local adapter class. Adds a public abstraction and an adapter whose methods still need stub-path tests; heavier than the module-helper pattern already used by `qif_writer` and `qif_loader`.
- Monkeypatching `pathlib.Path` methods (`Path.write_bytes`, `Path.exists`, and so on). Patches at the origin rather than the import location (`.claude/rules/python.md`, Pytest Rules) and affects every `Path` use in the worker process during the test.
- `pyfakefs`. New dependency, prohibited without explicit instruction (`.claude/rules/python.md`, Prohibited Behaviors).

## Q1. Per-Test Inventory

Signatures below are the current production signatures.

### `tests/controllers/test_qif_loader_protocol.py`

| Test (lines) | Writes or reads | Production function exercised |
|---|---|---|
| `test_load_transactions_with_stats_returns_stats` (189-232) | Writes `"!Type:Bank\nD01/01/2025\n^"` with `Path.write_text` and no encoding argument (221-222). `parse_qif_unified_protocol` is patched (219), so the only real read is the line-count read at `qif_loader.py:97-101`. | `load_transactions_with_stats(path: Path, encoding: str = "utf-8") -> tuple[list[ITransaction], ParseStats]` (`qif_loader.py:68-114`). It calls `open_for_read(path=path, binary=False, encoding=encoding, errors="replace")`. |

The test also re-imports `quicken_helper.controllers.qif_loader as ql` inside the function body (217) although the module is already imported at line 12.

### `tests/legacy/test_qdx_probe.py`

| Test (lines) | Writes or reads | Production function exercised |
|---|---|---|
| helper `_mk_qif` (14-20) | Writes a QIF body as UTF-8 text to `tmp_path / "sample.data_model"`. | (helper) |
| `test_read_bytes_reads_exact_file_bytes` (26-31) | Writes `b"\x00\x01ABC\xff"`; asserts the read equals it. | `read_bytes(p: Path) -> bytes` (39-41): `p.open("rb")`. |
| `test_iter_utf16le_strings_extracts_readable_runs` (67-72) | Nothing. `tmp_path` is declared and unused. | `iter_utf16le_strings(data: bytes, minlen: int = MIN_STR) -> Iterator[str]` (84-117), pure. |
| `test_count_qif_transactions_counts_caret_lines` (118-121) | Writes `"!Type:Bank\n^\n^\n^\n"`; asserts 3. | `count_qif_transactions(qif_path: Path) -> int` (155-162): `qif_path.open("r", encoding="utf-8", errors="ignore")`. |
| `test_run_probe_returns_report_and_no_artifacts_when_out_none` (127-146) | Writes zlib-compressed `<xml>hello</xml> moretext` as the QDX and the default two-caret QIF; `out=None`. Asserts report substrings, `artifacts == []`, and `transactions by '^' lines: 2`. | `run_probe(qdx: Path, qif: Path | None = None, out: Path | None = None) -> tuple[str, list[Path]]` (168-282). |
| `test_run_probe_writes_txt_and_artifacts_when_out_is_file` (149-164) | Writes `b"HEAD" + zlib(...) + b"TAIL"` and a three-caret QIF; `out = tmp_path / "probe.txt"`. Asserts the report file exists, every artifact exists, and one artifact name contains `00000004`. | `run_probe`: `out_dir.mkdir` (193), `out_blob.write_bytes` (265), `out_report.write_text(..., encoding="utf-8")` (280). |
| `test_run_probe_writes_txt_inside_dir_when_out_is_directory` (167-178) | Creates `outdir` with `mkdir()`, writes a zlib QDX; `qif=None`. Asserts `outdir/qdx_probe_report.txt` exists and the report is non-empty. | `run_probe`, directory branch (190-192). |

### `tests/legacy/test_qfx_to_txn.py`

| Test (lines) | Writes or reads | Production function exercised |
|---|---|---|
| `test_parse_qfx_uses_ofxparse_when_available` (56-133) | Writes `"dummy"` (UTF-8). A fake `ofxparse` module in `sys.modules` ignores the file object. | `parse_qfx(path: Path | str) -> list[dict[str, Any]]` (44-141): `read_text(encoding="utf-8", errors="ignore")` (50), then `p.open("rb")` passed to `OfxParser.parse` (59-60). |
| `test_parse_qfx_fallback_scans_stmttrn_blocks` (136-192) | Writes two `<STMTTRN>` blocks (UTF-8); a fake `ofxparse` raises, forcing the fallback scan over the text from line 50. | `parse_qfx`, fallback branch (93-141). |

`ofxparse` is not a declared dependency (`pyproject.toml` lines 23-25), so outside these tests the import at line 54 raises and the fallback runs.

### `tests/legacy/test_qif_to_csv_unit.py`

| Test (lines) | Writes or reads | Production function exercised |
|---|---|---|
| `test__open_for_write_uses_builtins_open` (69-101) | `builtins.open` is patched (94), so nothing is written; `tmp_path` is used only as a parent directory that already exists, so `path.parent.mkdir(parents=True, exist_ok=True)` (178) runs against the real file system. | `_open_for_write(path: Path, binary: bool = False, *, ensure_parent: bool = True, newline: str | None = "\n", encoding: str | None = "utf-8", **kwargs: Any) -> IO[Any]` (`qif_writer.py:167-192`). |

The other five tests in this file use the `memfs` fixture (23-66), which patches `builtins.open`; they do not use `tmp_path`.

### `tests/legacy/test_qif_writer.py`

All four tests call `write_qif(path: str | Path, txns: Iterable[Any], *, newline: str = "\n", encoding: str = "utf-8", ensure_parent: bool = True) -> int` (`qif_writer.py:395-459`) with a `tmp_path` file and read it back with `read_text(encoding="utf-8")`.

| Test (lines) | Assertions on the read-back text |
|---|---|
| `test_write_qif_emits_account_and_type_headers_and_resets_on_account_change` (15-73) | `!Account\nNChecking\nTBank\n^\n`, `!Type:Bank`, `!Account\nNSavings\nTBank\n^\n`, `!Type:Invst`, ordering. |
| `test_write_qif_writes_core_fields_memo_address_splits_and_terminator` (76-136) | `\n`-terminated D/T/P/M/L/N/C/A/S/E/$ lines, ordering, trailing `^`. |
| `test_write_qif_investment_fields_and_checknum_lines` (139-170) | `N99\n`, `NBuy\n`, `YAAPL\n`, `Q10\n`, `I123.45\n`, `O5.00\n`. |
| `test_write_qif_writes_to_path_with_utf8_encoding` (173-184) | `PCafé\n` after a UTF-8 round trip; trailing `^`. |

### `tests/legacy/test_qif_writer_extra.py`

Same function and read-back pattern as above.

| Test (lines) | Assertions |
|---|---|
| `test_write_qif_empty_input_produces_empty_output` (80-84) | File content equals `""` (the file is created and empty). |
| `test_write_qif_skips_optional_fields_when_missing` (87-126) | Core D/T/P present; no `\nM`, `\nL`, `\nN`, `\nC`, `\nA`, `\nS`, `\nE`, `\n$` within the record. |
| `test_write_qif_investment_minimal_action_only_skips_missing_security_fields` (129-153) | `NBuy\n` present; no `Y`, `\nQ`, `\nI`, `\nO`. |

## Q2. Seam Status and Callers per Production Function

| Function | Accepts stream, text, or injected opener today | Seam to use | Existing production callers |
|---|---|---|---|
| `qif_loader.load_transactions_with_stats` | Reads through module-level `open_for_read` (import location `quicken_helper.controllers.qif_loader`). | Existing; patch `ql.open_for_read`. No change. | `quicken_helper/controllers/data_session.py:65`; `quicken_helper/gui_viewers/convert_tab.py:272-278` (via `getattr`); `quicken_helper/gui_viewers/merge_tab.py:358` (via `getattr`). |
| `qif_writer.write_qif` | Opens through module-level `_open_for_write` (430-436); `legacy_write` (489-587) already writes to a `TextIO`. | Existing; patch `qw._open_for_write`. No change. | `quicken_helper/controllers/io_service.py:21,107` (imported as `legacy_write_qif`). |
| `qif_writer._open_for_write` | Calls `builtins.open` (183, 191). | Existing; test patches `builtins.open` and passes a stub path. No change. | `qif_writer.py:230, 280, 324, 364, 430`. |
| `qfx_to_txns.parse_qfx` | No. `Path(path)` conversion defeats a stub argument. | Replace `p.read_text(encoding="utf-8", errors="ignore")` with `with open_for_read(p, binary=False, encoding="utf-8", errors="ignore") as f: raw = f.read()` and `p.open("rb")` with `open_for_read(p, binary=True)`. Import `open_for_read` from `quicken_helper.utilities.core_util`. Signature unchanged. | `quicken_helper/gui_viewers/convert_tab.py:261-263`. |
| `qdx_probe.read_bytes` | Calls `p.open("rb")` on its argument. | Stub path object at the existing parameter (cast to `Path` in the test). No change. | `qdx_probe.py:181` (`run_probe`). (`probe_tab.py:193` is the `Path.read_bytes` method, not this function.) |
| `qdx_probe.count_qif_transactions` | Calls `qif_path.open(...)` on its argument. | Stub path object. No change. | `qdx_probe.py:270` (`run_probe`). |
| `qdx_probe.run_probe` | Reads through `read_bytes` and `count_qif_transactions` (module globals) and `qif.exists()`; writes through `Path.mkdir`, `Path.write_bytes`, `Path.write_text` on derived paths. | Add public helpers `ensure_dir(path: Path) -> None` (`path.mkdir(parents=True, exist_ok=True)`), `write_bytes(path: Path, data: bytes) -> None`, `write_text(path: Path, text: str) -> None` (`path.write_text(text, encoding="utf-8")`); call them at 193, 265, 280. Tests pass stub `qdx` and `qif` paths and patch the three helpers with an in-memory recorder. Signature unchanged. | `quicken_helper/gui_viewers/probe_tab.py:144`; `qdx_probe.main` (`qdx_probe.py:299`). |

Seam pattern, stated once: file-system access in each unit goes through a module-level boundary that tests replace at the import location of the unit under test (`.claude/rules/python.md`, Dependency seams, third bullet), and a boundary function's own body is tested by replacing the object it delegates to (`builtins.open` or a stub path). `qif_writer` and `qif_loader` already follow it; the change extends it to `qfx_to_txns` and the output side of `qdx_probe`.

Minimal production sketch (load-bearing text only):

```python
# quicken_helper/legacy/qfx_to_txns.py
from quicken_helper.utilities.core_util import open_for_read

    p = Path(path)
    with open_for_read(p, binary=False, encoding="utf-8", errors="ignore") as text_file:
        raw = text_file.read()
    ...
        with open_for_read(p, binary=True) as f:
            ofx_root: Any = parser_cls.parse(f)

# quicken_helper/legacy/qdx_probe.py
def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)

def write_bytes(path: Path, data: bytes) -> None:
    path.write_bytes(data)

def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")
```

Each new function needs a Google-style docstring per `.claude/rules/self-explanatory-code-commenting.md`.

Import safety: `qif_writer.py` already imports `quicken_helper.utilities` (line 35) and `qif_loader.py` imports `quicken_helper.utilities.core_util` (line 25), so importing `core_util` from `quicken_helper.legacy.qfx_to_txns` introduces no new package-level dependency direction.

## Q3. Behaviors the In-Memory Approach Must Preserve

- `write_qif` newline: it passes `newline="\n"` (default) to `_open_for_write`, which passes it to `open` (191). The capturing fake must construct `io.StringIO(newline=newline)` from the received argument. `io.StringIO` translates `"\n"` on write exactly as a text file does for `newline="\r\n"`, writes untranslated for `"\n"` and `""`, and writes `"\n"` for `None` on every platform. The original tests read back with `read_text`, which applies universal-newline translation on read; for the default `"\n"` the captured text equals the read-back text. The fake must also record `encoding` and `ensure_parent` so the UTF-8 test can assert `encoding == "utf-8"`.
- `write_qif` empty input: the original test proves the file is created and empty. The replacement asserts that the opener was called once and the captured text is `""`. The capture must happen in `close()` (as in `test_qif_writer.py:206-210`), because `write_qif` closes the stream through the `with` block.
- `write_qif` fake signature: `write_qif` calls `_open_for_write(p, binary=False, ensure_parent=..., newline=..., encoding=...)`. The existing CSV fakes accept only `(path, *, binary, newline)` (`test_qif_writer.py:201-203`, `test_qif_writer_extra.py:28-30`) and raise `TypeError` for `write_qif`; a QIF-specific fake is required.
- CSV line endings: `write_csv_quicken_windows` and `write_csv_quicken_mac` pass `newline=""` and set `lineterminator` (324-325, 364-365); the CRLF and LF assertions in `test_qif_writer_extra.py:184-235` already run in memory and are not changed.
- UTF-8: the `Café` test asserts the encoded round trip. Preserve it by asserting the captured encoding is `"utf-8"` and that `captured_text.encode(captured_encoding).decode("utf-8")` contains `PCafé\n`.
- `parse_qfx` decoding: `Path.read_text(encoding="utf-8", errors="ignore")` is `open(p, "r", encoding="utf-8", errors="ignore").read()` with `newline=None`. `open_for_read(p, binary=False, encoding="utf-8", errors="ignore")` calls `open(p, "r", encoding="utf-8", errors="ignore")`, which is the same call. The text read stays outside the `try` (a missing file still raises before the `ofxparse` attempt), and the binary read stays inside it. The fake should return `io.StringIO(text)` for `binary=False` and `io.BytesIO(data)` for `binary=True`, and record the `binary`, `encoding`, and `errors` arguments so the test can assert them.
- `count_qif_transactions`: opens text mode, `encoding="utf-8"`, `errors="ignore"`, iterates lines, counts `line.strip() == "^"`. The stub path's `open` returns `io.StringIO(body)` and records `(mode, encoding, errors)`.
- `read_bytes`: binary mode, returns all bytes including `\x00` and `\xff`. The stub returns `io.BytesIO(data)` for mode `"rb"`.
- `run_probe` directory creation: `.txt` output creates `out.parent`; any other output creates `out` itself; both with `parents=True, exist_ok=True`. Artifacts are named `zlib_{off:08X}.bin` in the output directory and are returned in order. The report is written with `encoding="utf-8"` after all artifacts. The existence check `qif.exists()` gates the QIF section.
- `load_transactions_with_stats`: counts `len(text.splitlines())` of the text from `open_for_read`; the fake must return a context-manager-capable `io.StringIO`. The current input has 3 lines, so the existing `lines_read > 0` assertion can be kept or tightened to `== 3`.

## Q4. Inherently File-System Behavior and How to Cover It

| Behavior | Current proof | In-memory replacement |
|---|---|---|
| Output directory created (`run_probe`, both branches) | Implicit: later writes succeed. | Recorder fake for `qdx.ensure_dir` stores the path in a `dirs` set; assert `Path(...).parent in dirs` (`.txt` case) and `out_dir in dirs` (directory case). |
| Report written / exists | `out_txt.exists()`, `report_file.exists()` | Recorder for `qdx.write_text` stores `files[path] = text`; assert the expected path is a key and the stored text equals the returned report. |
| Artifacts written / exist | `all(p.exists() for p in artifacts)` | Recorder for `qdx.write_bytes`; assert every returned artifact path is a key in `files` and one name contains `00000004`. |
| QIF existence gate | Real file exists. | Stub `qif` path whose `exists()` returns `True`; the directory-case test keeps `qif=None` for the `False` branch. |
| `_open_for_write` parent creation | Real `mkdir` on an existing `tmp_path`. | Stub path whose `parent.mkdir` records `(parents, exist_ok)`; `builtins.open` stays patched. The assertion gains a check of `parents=True, exist_ok=True`. |
| Helper bodies (`ensure_dir`, `write_bytes`, `write_text`) | (new) | Call each helper with a recording stub path and assert the delegated method and arguments; add one negative test per helper in which the stub raises `OSError` and the helper propagates it. |
| Missing-file errors | No current test in the six files asserts one. | Not required. Optional: patch `qfx.open_for_read` to raise `FileNotFoundError` and assert `parse_qfx` propagates it (the text read is outside the `try`). |

Existing repository patterns to reuse:

- Capturing opener patched at the import location: `tests/legacy/test_qif_writer.py:190-221` and `tests/legacy/test_qif_writer_extra.py:15-74` (extend the fake signature for `write_qif`).
- `builtins.open` replacement for a boundary helper's own body: `tests/utilities/test_core_utilities.py:27-71` and `tests/legacy/test_qif_to_csv_unit.py:69-101`.
- There is no `conftest.py` and no `__init__.py` under `tests/`, so a shared test-support module is not importable without new packaging; keep each fake inside the test file that uses it.

## Q5. Sizes, Coverage, and Branch Preservation

### File sizes (logical lines, read with the Read tool) and projections

| File | Today | Projected | Tier |
|---|---|---|---|
| `quicken_helper/legacy/qdx_probe.py` | 315 | about 350 (three helpers with docstrings) | below 500 |
| `quicken_helper/legacy/qfx_to_txns.py` | 141 | about 146 | below 500 |
| `quicken_helper/legacy/qif_writer.py` (unchanged) | 587 | 587 | guidance tier (500); no action required |
| `quicken_helper/controllers/qif_loader.py` (unchanged) | 172 | 172 | below 500 |
| `tests/legacy/test_qdx_probe.py` | 178 | about 280 (stub path class, recorder fixture, six helper tests) | below 500 |
| `tests/legacy/test_qfx_to_txn.py` | 192 | about 240 (fake opener, optional empty and malformed tests) | below 500 |
| `tests/legacy/test_qif_to_csv_unit.py` | 391 | about 400 | below 500 |
| `tests/legacy/test_qif_writer.py` | 381 | about 410 (QIF capture helper) | below 500 |
| `tests/legacy/test_qif_writer_extra.py` | 235 | about 265 | below 500 |
| `tests/controllers/test_qif_loader_protocol.py` | 232 | about 240 | below 500 |

None of these files is listed in `config/file-size-baseline.json` (a search of `config/` for the four module names returned no match), and none approaches 700 or 800.

### Coverage today

Source: `.dev/active/0022-harness-baseline-integration/evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`; `artifacts/python/coverage.json` holds the same totals (`covered_lines` 2789 of 4338, `covered_branches` 594 of 1346).

| Module | Line % | Branch % |
|---|---|---|
| `quicken_helper/controllers/qif_loader.py` | 87.50 | n/a (0 branches) |
| `quicken_helper/legacy/qdx_probe.py` | 74.74 (142/190) | 62.50 |
| `quicken_helper/legacy/qfx_to_txns.py` | 94.12 | 80.00 |
| `quicken_helper/legacy/qif_writer.py` | 93.42 | 81.37 |
| `quicken_helper/utilities/core_util.py` (unchanged) | 64.90 | 53.95 |

Repository totals: line 64.29% against a 64% floor (margin 12 covered lines); branch 44.13% against a 44% floor. `ceil(0.44 * 1346) = 593`, so the branch margin is one covered branch. Losing two covered branches fails `Enforce Python coverage thresholds`.

### Lines and branches reached only through the `tmp_path` tests (from `artifacts/python/lcov.info`)

- `qdx_probe.py`: `read_bytes` (39-41), `count_qif_transactions` (155-162), and `run_probe` output and QIF branches (186-194, 263-266, 269-276, 279-280). Branch outcomes: `if out` (186) both, `.suffix == ".txt"` (187) both, `if out_dir` (263) both, `if qif and qif.exists()` (269) both, `if out_report` (279) both. The three reworked `run_probe` tests must keep the same input variants (out `None` with a QIF; `.txt` out with a QIF; directory out without a QIF) to keep every outcome.
- `qfx_to_txns.py`: all of `parse_qfx` (44-141), including `if parser_cls is None`, `if accounts`, `if not transactions`, the `except` fall-through, and the fallback loop. The fake `ofxparse` modules are unchanged, so the same branches run.
- `qif_writer.py`: `write_qif` (424-459) is also reached by `test_write_qif_basic_bank_record_in_memory` through `memfs`; `_open_for_write` lines 176-180, 185, 187, 190 are reached by the five `memfs` tests. Lines 179-180 (`except Exception: pass`) are reached because `Path("MEM://...").parent.mkdir` raises on Windows. After the change, `test__open_for_write_uses_builtins_open` with a stub path still reaches 176-178, 182, 185, 187, 190.
- `qif_loader.py`: lines 97-101 stay reached because the real `load_transactions_with_stats` body runs with a patched `open_for_read`.

### New seam lines and the tests they need

| New or changed line | Covering test |
|---|---|
| `qdx_probe.ensure_dir`, `write_bytes`, `write_text` bodies (3 statements plus 3 `def` lines) | One positive and one `OSError` propagation test each, with a recording stub path. |
| `qdx_probe.run_probe` call sites 193, 265, 280 | The three reworked `run_probe` tests (helpers patched). |
| `qfx_to_txns` import and the two `open_for_read` blocks | The two reworked `parse_qfx` tests; optional empty-input (`""` returns `[]`) and malformed-input (unterminated `<STMTTRN>`, non-numeric `TRNAMT`) tests. |

The seams add no branch, so the branch denominator (1346) does not change. Projected `qdx_probe.py` line coverage: 148/196 = 75.5%; `qfx_to_txns.py` stays at or above 94.12%. All per-file figures stay at or above the `Phase 0 baseline` and above the `CLAUDE.md` thresholds (64% line, 44% branch).

## Q6. Pyright Strict Implications

- `open_for_read` overloads (`core_util.py:50-58`) declare `binary` without a default in both overloads, so each call must pass `binary=True` or `binary=False` explicitly to select `IO[bytes]` or `IO[str]`; `qif_loader.py:46-48` already does so. `raw = text_file.read()` then types as `str`, and the binary handle passed to `parser_cls.parse` (typed `Any`) needs no cast.
- New `qdx_probe` helpers take and return concrete types (`Path`, `bytes`, `str`, `None`); no `Any`, no `Protocol`, no `Callable` parameter.
- Public helper names avoid `reportPrivateUsage` in tests that call them directly; private names would require new `# type: ignore[reportPrivateUsage]` lines, which are not a pre-authorized suppression (`.claude/rules/python-suppressions.md`).
- Test stub paths are passed as `cast(Path, stub)`; `cast` needs no suppression. Stub `open` methods return `io.StringIO` or `io.BytesIO` (typed `IO[Any]` or a union); stub `mkdir` uses keyword-only `parents: bool = False, exist_ok: bool = False`.
- Replacement callables passed to `monkeypatch.setattr` should be fully annotated, for example `def fake_open(path: Path, binary: bool = False, *, ensure_parent: bool = True, newline: str | None = "\n", encoding: str | None = "utf-8", **kwargs: object) -> io.StringIO`. The existing `# type: ignore` comments in untouched lines are not extended; no new suppression is required by this design.
- `pyproject.toml` pins `pythonVersion = "3.12"` and `pythonPlatform = "Windows"` (lines 98-102); nothing in the design depends on platform-specific typing.

## Numeric Derivation Evidence

### N1. `tmp_path`, `tmpdir`, and `tempfile` occurrence lines in the six files (current state; the acceptance criterion reduces it to 0)

- Complete Family: every source line in the six in-scope test files that contains `tmp_path`, `tmpdir`, or `tempfile`, including fixture parameters, helper parameters, and path expressions.
- Exhaustive Search Scope: `tests/` excluding `tests/gui_viewers/test_merge_tab.py`.
- Inclusion Rules: any line containing one of the three tokens.
- Exclusion Rules: `tests/gui_viewers/test_merge_tab.py` (out of scope by owner decision).
- Primary Search Strategy or Query Expression: Grep `tmp_path|tmpdir|tempfile` over `tests/`, count mode.
- Primary Member Set: per-file counts `test_qif_loader_protocol.py` 2, `test_qdx_probe.py` 17, `test_qfx_to_txn.py` 4, `test_qif_to_csv_unit.py` 2, `test_qif_writer.py` 8, `test_qif_writer_extra.py` 6 (and `test_merge_tab.py` 3, excluded).
- Primary Count: 39.
- Cross-check Search Strategy or Query Expression: Grep `tmp_path` in content mode with glob `!**/test_merge_tab.py`, plus a separate Grep `tmpdir|tempfile|TemporaryDirectory|mkdtemp|NamedTemporaryFile` over `tests/`.
- Cross-check Member Set: `test_qif_loader_protocol.py:190,221`; `test_qdx_probe.py:15,18,26,28,67,118,120,128,133,135,149,153,156,157,167,169,171`; `test_qfx_to_txn.py:57,116,137,172`; `test_qif_to_csv_unit.py:70,97`; `test_qif_writer.py:16,56,77,102,139,160,173,179`; `test_qif_writer_extra.py:80,82,87,104,130,145`. The second query returned no match.
- Cross-check Count: 39.
- Member-set Comparison: the per-file counts of the enumerated line set equal the primary per-file counts (2, 17, 4, 2, 8, 6); no `tmpdir` or `tempfile` member exists. The sets agree.

### N2. `tmp_path` parameter declarations (tests to rework plus one helper)

- Complete Family: function parameters annotated `tmp_path: Path` in the six files, single-line and multi-line signatures.
- Exhaustive Search Scope: same as N1.
- Inclusion Rules: a parameter declaration `tmp_path: Path`.
- Exclusion Rules: path expressions that use `tmp_path` without declaring it.
- Primary Search Strategy or Query Expression: Grep `tmp_path: Path`, count mode, glob `!**/test_merge_tab.py`.
- Primary Member Set: per-file 1, 7, 2, 1, 4, 3.
- Primary Count: 18.
- Cross-check Search Strategy or Query Expression: read each file and list the function owning each declaration.
- Cross-check Member Set: `test_load_transactions_with_stats_returns_stats`; `_mk_qif` (helper), `test_read_bytes_reads_exact_file_bytes`, `test_iter_utf16le_strings_extracts_readable_runs`, `test_count_qif_transactions_counts_caret_lines`, `test_run_probe_returns_report_and_no_artifacts_when_out_none`, `test_run_probe_writes_txt_and_artifacts_when_out_is_file`, `test_run_probe_writes_txt_inside_dir_when_out_is_directory`; `test_parse_qfx_uses_ofxparse_when_available`, `test_parse_qfx_fallback_scans_stmttrn_blocks`; `test__open_for_write_uses_builtins_open`; the four `test_qif_writer.py` tests listed in Q1; the three `test_qif_writer_extra.py` tests listed in Q1.
- Cross-check Count: 18 (17 tests and 1 helper).
- Member-set Comparison: per-file counts of the named functions equal the primary per-file counts. The sets agree.

### N3. Production files changed

- Complete Family: production modules under `quicken_helper/` exercised by the 17 tests in N2.
- Exhaustive Search Scope: `quicken_helper/controllers/qif_loader.py`, `quicken_helper/legacy/qif_writer.py`, `quicken_helper/legacy/qfx_to_txns.py`, `quicken_helper/legacy/qdx_probe.py`.
- Inclusion Rules: a module whose exercised code performs direct file-system access that neither an existing module-level boundary helper nor a caller-supplied path object can replace.
- Exclusion Rules: modules whose I/O already goes through a patchable module-level helper.
- Primary Search Strategy or Query Expression: per-function classification from reading the four modules (Q2 table).
- Primary Member Set: `qdx_probe.py` (derived output paths at 193, 265, 280), `qfx_to_txns.py` (`Path(path)` conversion before 50 and 59).
- Primary Count: 2.
- Cross-check Search Strategy or Query Expression: Grep `\.open\(|read_text\(|write_text\(|write_bytes\(|\.mkdir\(|\.exists\(|\bopen\(` over `quicken_helper/legacy/` and `quicken_helper/controllers/qif_loader.py`, then classification of each hit.
- Cross-check Member Set: `qif_loader.py` no hit; `qif_writer.py` 178, 183, 191, all inside `_open_for_write` (existing helper, excluded); `qdx_probe.py` 40 and 158 (caller-supplied path, excluded), 269 (caller-supplied path, excluded), 295 (`main`, not exercised by these tests, excluded), 193, 265, 280 (derived paths, included); `qfx_to_txns.py` 50, 59 (included).
- Cross-check Count: 2 files (`qdx_probe.py`, `qfx_to_txns.py`).
- Member-set Comparison: both strategies select exactly `qdx_probe.py` and `qfx_to_txns.py`. The sets agree.

## Requirements Mapping

| Acceptance criterion (spec draft) | Design element |
|---|---|
| A search of the six files for `tmp_path`, `tmpdir`, and `tempfile` returns no match. | All 39 lines (N1) removed; the unused `tmp_path` parameter at `test_qdx_probe.py:67` is deleted; `_mk_qif` is replaced by an in-memory stub path factory. |
| Launcher suite exits 0 and no per-file coverage figure under `quicken_helper/` drops. | Same inputs and branch variants are kept (Q5); seams add covered lines and no branches. |
| Any production seam has its own unit tests and meets the `CLAUDE.md` thresholds. | Six helper tests in `tests/legacy/test_qdx_probe.py`; `parse_qfx` routing covered by the reworked tests plus optional empty and malformed tests in `tests/legacy/test_qfx_to_txn.py`. |
| `tests/gui_viewers/test_merge_tab.py` is not modified. | No task touches it; final evidence lists the branch diff file names. |
| Seeded condition "parity of written output between the path-based and stream-based entry points". | Not applicable under the selected design, because no second entry point is added. Record this disposition in the plan. |

## Testing Implications

- Each reworked test keeps its Arrange inputs and every original assertion, mapped to the in-memory equivalent listed in Q3 and Q4. The plan should carry an old-assertion to new-assertion table per test so review can confirm no assertion is weakened.
- Use `monkeypatch.setattr(module, "name", fake)` with the module object imported at the top of the test file; do not assign module attributes directly and do not patch `pathlib.Path`.
- Remove the redundant in-function import at `tests/controllers/test_qif_loader_protocol.py:217`.
- Task checks run the touched test files through the launcher with a test selection; the full suite runs only at the `Phase 0 baseline` and in the final QA loop (`## Test Cadence (Mandatory)`).
- Coverage reads use the dotted module form (`--cov=quicken_helper.legacy.qdx_probe`), and branch figures come from the JSON report.

## Risks

- Branch margin: one covered branch above the 44% floor. Any lost branch outcome in `run_probe` or `parse_qfx` fails CI. Mitigation: identical input variants; compare per-file branch figures with the `Phase 0 baseline` before the final QA loop.
- Per-file default thresholds: `qdx_probe.py` is below the 85% line and 75% branch defaults before and after the change (74.74% and 62.50% today), mainly from `main()` (286-311) and the ZIP branch (205-217). `CLAUDE.md` thresholds (64%, 44%) govern under the threshold-precedence rule. A reviewer applying the defaults per changed file would flag it; the plan should cite the precedence rule. Optional mitigation: tests for `main()` through `monkeypatch` of `sys.argv` and `qdx.run_probe`, and for the ZIP branch with an in-memory `zipfile` payload.
- `memfs` on non-Windows hosts: `Path("MEM://out.data_model").parent` is `MEM:`; on Windows `mkdir` raises (`:` is invalid), which is why `qif_writer.py:179-180` is covered. On Linux the same call creates a `MEM:` directory in the working directory and leaves 179-180 uncovered. CI runs the tests on Windows, so CI is unaffected; a local run in the Linux dev container differs. This is pre-existing and outside the acceptance criteria; record it as a follow-up candidate.
- Two reads in `parse_qfx` remain (text then binary). This preserves current behavior; merging them is out of scope.
- `test_merge_tab.py` replaces `quicken_helper.legacy.qif_writer` and `quicken_helper.controllers.qif_loader` in `sys.modules` through `monkeypatch.setitem` (lines 783-800). The reworked tests use the module objects bound at collection time, so the replacement does not affect them; avoid in-function re-imports.
- Batch budget: two production Python files, within the direct-mode cap of three.

## Recommended Task Ordering

1. Phase 0: static baselines and the one `Phase 0 baseline` pytest coverage run (records per-file figures for the four modules).
2. Phase 1 (test-only, no production change): rework `tests/controllers/test_qif_loader_protocol.py` (patch `ql.open_for_read`); add a QIF capture helper and rework the four `tmp_path` tests in `tests/legacy/test_qif_writer.py`; the same for the three tests in `tests/legacy/test_qif_writer_extra.py`; rework `test__open_for_write_uses_builtins_open` with a stub path in `tests/legacy/test_qif_to_csv_unit.py`.
3. Phase 2: route `parse_qfx` reads through `open_for_read` in `quicken_helper/legacy/qfx_to_txns.py`; rework the two tests and add the optional empty and malformed tests in `tests/legacy/test_qfx_to_txn.py`.
4. Phase 3: add `ensure_dir`, `write_bytes`, `write_text` to `quicken_helper/legacy/qdx_probe.py` and use them in `run_probe`; add the six helper tests; rework `read_bytes`, `count_qif_transactions`, and the three `run_probe` tests with stub paths and the recorder; remove the unused fixture at line 67 and `_mk_qif`.
5. Final: acceptance-criteria search, final QA loop with coverage, per-file comparison with the `Phase 0 baseline`, and a branch file list proving `tests/gui_viewers/test_merge_tab.py` is unchanged.

Rationale: the test-only phase carries no production risk and proves the capture pattern; the smallest production change precedes the largest.

## Automation Feasibility

Fully automatable. Every step is a file edit, a toolchain command (Black, Ruff, Pyright, the pytest launcher), a Grep search, or a git file listing. No step needs a GUI, network access, external credentials, or owner input beyond the existing acceptance criteria. The only manual consideration is reviewer judgment on assertion equivalence, which the per-test assertion mapping table supports.

## Pre-Mortem

- Review checklists: a reviewer could block on missing Google-style docstrings for the three new helpers, on a new `# type: ignore` or `# noqa`, or on an assertion judged weaker (for example dropping the UTF-8 round trip). Mitigation: the plan requires docstrings per `.claude/rules/self-explanatory-code-commenting.md`, public helper names (no `reportPrivateUsage`), and an old-to-new assertion table per reworked test.
- Coverage: the branch total is one covered branch above 44%, and `qdx_probe.py` and `qfx_to_txns.py` lines are reached only by the reworked tests. Mitigation: keep each `run_probe` input variant, add no production branch, compare per-file line and branch figures with the `Phase 0 baseline` from the JSON report, and cite `CLAUDE.md` threshold precedence for `qdx_probe.py`.
- Mirror parity: not applicable; no `.claude/`, `.agents/`, `.codex/`, `.github/`, or `extensions/` file and no fact stated by the execution-environment brief is changed.
- File size: every touched file is projected below 500 logical lines, and `qif_writer.py` (587, unchanged) is not edited. Mitigation: keep fakes local to each test file and re-measure each touched file before review.
- Test isolation: a direct module attribute assignment or a `pathlib.Path` patch would leak across tests in an xdist worker. Mitigation: only `monkeypatch.setattr` and `monkeypatch.setitem`, recorder state created per test, no in-function re-imports, and no shared mutable module-level fake state.
- CI-only behavior: CI runs pytest on Windows (Python 3.13) and Pyright on Linux pinned to Windows; the `memfs` `MEM:` path behaves differently on Linux. Mitigation: the design adds no platform-dependent path, the plan records the Linux `memfs` difference as pre-existing, and the gate evidence comes from the Windows CI job or a Windows local run.
- Evidence: missing baseline, final-QA, or coverage-comparison artifacts would make the audit incomplete. Mitigation: write every artifact under `.dev/active/0026-unit-test-policy-tmp-path-removal/evidence/<kind>/` with a clock-read UTC stamp and the `Timestamp`, `Command`, `EXIT_CODE`, and `Output Summary` fields, including the acceptance-criteria search output and the branch file list.

research-path: .dev/active/0026-unit-test-policy-tmp-path-removal/research/2026-12-02T15-30-tmp-path-removal-research.md
