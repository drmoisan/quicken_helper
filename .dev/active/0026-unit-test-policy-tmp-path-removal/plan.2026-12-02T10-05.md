# unit-test-policy-tmp-path-removal - Plan

- **Issue:** #26
- **Parent (optional):** none
- **Owner:** drmoisan
- **Last Updated:** 2026-12-02
- **Status:** Draft
- **Version:** 0.3
- **Work Mode:** full-feature
- **Spec:** `.dev/active/0026-unit-test-policy-tmp-path-removal/spec.md` (AC-1 to AC-16)
- **Research (design of record):** `.dev/active/0026-unit-test-policy-tmp-path-removal/research/2026-12-02T15-30-tmp-path-removal-research.md` (Q2 seams, Q3 preserved behaviors, Q5 branch outcomes)

## Required References

- Policy reading order: `.claude/skills/policy-compliance-order/SKILL.md`; rules `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/rules/python-suppressions.md`, `.claude/rules/self-explanatory-code-commenting.md`, `.claude/rules/tonality.md`.
- Tool routes, the test-execution launcher, Poetry forms, and command-text restrictions: `.claude/skills/execution-environment/SKILL.md`; this plan does not restate them. Evidence conventions: `.claude/skills/evidence-and-timestamp-conventions/SKILL.md`.

## Execution Terms

- `FEATURE` is `.dev/active/0026-unit-test-policy-tmp-path-removal`. `SCRATCH` resolves to `<session scratchpad>/issue-26/`; helper files are named `issue-26-<purpose>.<ext>` (the guard plugin is the module `issue_26_fs_guard.py`). Artifacts record the token `SCRATCH`, never a host path.
- Runtime tiers: pytest=CURRENT (`FEATURE/evidence/baseline/test-cadence-tier.2026-12-02T15-18.md`, reason `TIER_CONFIG_MISSING`). The `Phase 0 baseline` and the final QA loop are local full runs; task checks and phase gates run selections (`## Test Cadence (Mandatory)`).
- Evidence: every artifact is `<name>.<timestamp>.md` with the UTC write time and carries `Timestamp:`, `Command:`, `EXIT_CODE:`, `Output Summary:`. The spec's `evidence/qa/` and `evidence/coverage/` are non-canonical: `EVIDENCE_LOCATION_OVERRIDE_REJECTED: evidence/qa/ and evidence/coverage/ replaced with FEATURE/evidence/qa-gates/`.
- `BASE` is the output of `git merge-base origin/main HEAD` (the spec's `main...HEAD`). The executor does not commit or push, so every name-listing diff is paired with `git status --porcelain`; the orchestrator re-runs [P4-T3] on the committed head.
- Spec AC-3 names a direct `poetry run pytest --collect-only`; the test-execution hook denies direct runners, so collection runs through the launcher pytest suite with `--collect-only -q`. `logs/` exists at the repository root before any run. `jq` is not installed; JSON is read by Python helpers through the Poetry `run python` form.
- Selections: U1 = `tests/controllers/test_qif_loader_protocol.py`, `tests/legacy/test_qif_writer.py`, `tests/legacy/test_qif_writer_extra.py`, `tests/legacy/test_qif_to_csv_unit.py` (modules `quicken_helper.controllers.qif_loader`, `quicken_helper.legacy.qif_writer`); U2 = `tests/legacy/test_qfx_to_txn.py` (`quicken_helper.legacy.qfx_to_txns`); U3 = `tests/legacy/test_qdx_probe.py` (`quicken_helper.legacy.qdx_probe`). A search of `tests/` for `qfx_to_txns`, `qdx_probe`, `parse_qfx`, and `run_probe` returns only the U2 and U3 files, so no other test asserts the changed modules.
- Phase coverage (caller requirement): each phase gate runs its union once in coverage mode with the dotted `--cov=` modules of its selection, `--cov-branch`, and `--cov-report=term-missing`, and compares the per-module figures with the same selection's Phase 0 run ([P0-T3]). Selection figures are compared only with selection figures.

### Helpers (created by the named task, under `SCRATCH`)

- `issue_26_fs_guard.py` ([P0-T3]): a pytest plugin loaded with `-p issue_26_fs_guard` and `PYTHONPATH` set to `SCRATCH`. From the start of setup to the end of teardown of each guarded test (`### Guarded Tests`, matched by file name and function name), it wraps `builtins.open`, `io.open`, `os.open`, `os.mkdir`, `os.makedirs`, `os.remove`, `os.unlink`, `os.rmdir`, and `os.utime` with recorders that delegate to the original, and it marks the call report of a guarded test failed, naming each recorded call, when any recorder fired. Unguarded tests are unaffected.
- `issue-26-coverage.py` ([P0-T2]): `--save <label>` copies `artifacts/python/coverage.json` to `SCRATCH/issue-26-cov-<label>.json`; `--summary` prints totals as covered/total lines and branches with percentages to two decimals and the per-file table; `--compare <label> --files <paths or all>` prints one PASS or FAIL line per file and metric (line percent, branch percent, covered branch count, and `num_branches` equality for `quicken_helper/legacy/qdx_probe.py`, `quicken_helper/legacy/qfx_to_txns.py`, and the totals), plus the 64% line and 44% branch total thresholds for `all`, and exits 1 on any FAIL. File keys of `coverage.json` and `--files` arguments are compared after replacing `\` with `/`.
- `issue-26-ac-checks.py` ([P0-T4]): prints one PASS or FAIL line per element of `### Check Elements` for `--task <id>` or `--all`, reads BASE text through `git show`, uses `ast`, and exits 1 on any FAIL. It holds `### Task Scope` as a literal table (task id to files, token-rule region, and the names of the tests and helpers the task reworks or adds); `--task <id>` evaluates each element only over that task's row, and `--all` evaluates every element over the union of all rows with the whole-file token rule on every listed file.

### Task Scope (the C0 table of `issue-26-ac-checks.py`)

| Task | File | Token region | Reworked or added names |
|---|---|---|---|
| P1-T1 | `tests/controllers/test_qif_loader_protocol.py` | whole file | reworked `test_load_transactions_with_stats_returns_stats` |
| P1-T2 | `tests/legacy/test_qif_writer.py` | whole file | added `_capture_qif`; reworked `test_write_qif_emits_account_and_type_headers_and_resets_on_account_change`, `test_write_qif_writes_core_fields_memo_address_splits_and_terminator`, `test_write_qif_investment_fields_and_checknum_lines`, `test_write_qif_writes_to_path_with_utf8_encoding` |
| P1-T3 | `tests/legacy/test_qif_writer_extra.py` | whole file | added `_capture_qif`; reworked `test_write_qif_empty_input_produces_empty_output`, `test_write_qif_skips_optional_fields_when_missing`, `test_write_qif_investment_minimal_action_only_skips_missing_security_fields` |
| P1-T4 | `tests/legacy/test_qif_to_csv_unit.py` | whole file | reworked `test__open_for_write_uses_builtins_open` |
| P2-T1 | `quicken_helper/legacy/qfx_to_txns.py` | whole file | none |
| P2-T2 | `tests/legacy/test_qfx_to_txn.py` | whole file | reworked the two `parse_qfx` tests; added the four qfx tests of `### Guarded Tests` |
| P3-T1 | `quicken_helper/legacy/qdx_probe.py` | whole file | none |
| P3-T2 | `tests/legacy/test_qdx_probe.py` | the names in this row only | added `_StubPath` and the eight helper tests of `### Guarded Tests`; reworked `test_read_bytes_reads_exact_file_bytes`, `test_iter_utf16le_strings_extracts_readable_runs`, `test_count_qif_transactions_counts_caret_lines` |
| P3-T3 | `tests/legacy/test_qdx_probe.py` | whole file | reworked the three `run_probe` tests of `### Guarded Tests` |

### Guarded Tests

- Reworked (17): `test_load_transactions_with_stats_returns_stats`; `test_read_bytes_reads_exact_file_bytes`, `test_iter_utf16le_strings_extracts_readable_runs`, `test_count_qif_transactions_counts_caret_lines`, `test_run_probe_returns_report_and_no_artifacts_when_out_none`, `test_run_probe_writes_txt_and_artifacts_when_out_is_file`, `test_run_probe_writes_txt_inside_dir_when_out_is_directory`; `test_parse_qfx_uses_ofxparse_when_available`, `test_parse_qfx_fallback_scans_stmttrn_blocks`; `test__open_for_write_uses_builtins_open`; the four `test_write_qif_*` tests of `tests/legacy/test_qif_writer.py`; the three `test_write_qif_*` tests of `tests/legacy/test_qif_writer_extra.py`.
- Added (12): in `tests/legacy/test_qfx_to_txn.py`, `test_parse_qfx_returns_empty_list_for_empty_text`, `test_parse_qfx_returns_empty_list_for_unterminated_stmttrn`, `test_parse_qfx_non_numeric_trnamt_yields_zero_amount`, `test_parse_qfx_propagates_file_not_found_from_open_for_read`; in `tests/legacy/test_qdx_probe.py`, `test_ensure_dir_creates_directory_with_parents_and_exist_ok`, `test_ensure_dir_propagates_os_error`, `test_write_bytes_writes_data_to_path`, `test_write_bytes_writes_empty_bytes`, `test_write_bytes_propagates_os_error`, `test_write_text_writes_utf8_text`, `test_write_text_writes_empty_text`, `test_write_text_propagates_os_error`.

### Check Elements

- C0 (every task, over its files): no `tmp_path`, `tmpdir`, `tempfile`, `pyfakefs`, `setattr(Path`, `setattr(pathlib`, or `setattr("pathlib` token, except that at [P3-T2] the token rule covers only the tests [P3-T2] reworks or adds and the whole-file token rule for `tests/legacy/test_qdx_probe.py` applies from [P3-T3]; no `Import` or `ImportFrom` node naming `quicken_helper.controllers.qif_loader` or `quicken_helper.legacy.qif_writer` inside a test reworked or added by this feature or inside `_capture_qif`, except the `_open_for_write` import statement of `test__open_for_write_uses_builtins_open`, whose text equals BASE (the BASE-unchanged in-function imports of `_capture_csv_text` and the CRLF and LF tests are governed by C3); for each reworked test, the count of `ast.Assert` nodes is at least its BASE count. The files, token region, and reworked or added names of each task are the rows of `### Task Scope`.
- C1 [P1-T1]: the loader test has no `tmp_path` parameter, contains `monkeypatch.setattr(ql, "open_for_read"` and `lines_read == 3`.
- C2 [P1-T2], [P1-T3] (each task over its own file only; `--all` over both): the file defines `_capture_qif`, whose source contains `StringIO(newline=newline)`, `def close`, `encoding`, and `ensure_parent`; each reworked `write_qif` test calls `_capture_qif`; the UTF-8 test contains `"utf-8"` and `PCafé`; the empty-input test contains `== ""` and `== 1`.
- C3 [P1-T2], [P1-T3]: the source of `_capture_csv`, `_capture_csv_and_args`, `_capture_csv_text`, `test_write_csv_quicken_windows_uses_crlf_line_endings`, and `test_write_csv_quicken_mac_uses_lf_line_endings` equals BASE, each name compared in the in-scope file that defines it at BASE (`_capture_csv` in `tests/legacy/test_qif_writer.py`, checked at [P1-T2]; the other four in `tests/legacy/test_qif_writer_extra.py`, checked at [P1-T3]; `--all` checks all five).
- C4 [P1-T4]: `test__open_for_write_uses_builtins_open` contains `parents`, `exist_ok`, and `called["open"] is True`.
- C5 [P2-T1]: `parse_qfx` holds exactly two `open_for_read` calls: one with `binary=False`, `encoding="utf-8"`, `errors="ignore"` outside every `Try` node, one with `binary=True` inside a `Try` body; no `read_text` or `open` attribute call; the module has `from quicken_helper.utilities.core_util import open_for_read`; the `ast.dump` of the arguments and return annotation of every BASE top-level function equals the current one.
- C6 [P2-T2]: both reworked tests contain `monkeypatch.setattr(qfx, "open_for_read"`; the four added qfx tests exist, each contains `monkeypatch.setitem(sys.modules, "ofxparse"`; the TRNAMT test contains `"0.00"`; the missing-file test contains `pytest.raises(FileNotFoundError)`.
- C7 [P3-T1]: `ensure_dir(path: Path) -> None`, `write_bytes(path: Path, data: bytes) -> None`, and `write_text(path: Path, text: str) -> None` exist, each docstring contains `Args:` and `Raises:`, each body holds one statement after the docstring and no `If` or `Try` node; `run_probe` calls the three by name and holds no `mkdir`, `write_bytes`, or `write_text` attribute call; the C5 signature check passes for `qdx_probe.py`.
- C8 [P3-T2]: the eight helper tests exist; `test_iter_utf16le_strings_extracts_readable_runs` has no parameter; the `read_bytes` and `count_qif_transactions` tests contain `cast("Path"`.
- C9 [P3-T3]: `_mk_qif` is not defined; each `run_probe` test contains `monkeypatch.setattr(qdx, "ensure_dir"`, `"write_bytes"`, and `"write_text"`; the `out=None` test contains `out=None`; the `.txt` test contains `probe.txt` and `00000004`; the directory test contains `qif=None` and `qdx_probe_report.txt`.

### Assertion Mapping (AC-4)

| Test | Original assertions | Replacement |
|---|---|---|
| `test_load_transactions_with_stats_returns_stats` | 2 txns; `lines_read > 0`; 2 parsed; no errors; 100.0 rate | Same input text through a fake `ql.open_for_read` returning `io.StringIO`; `lines_read == 3`; the other four unchanged |
| Four `write_qif` tests of `test_qif_writer.py` | Substring and order checks on `read_text` output | Identical checks on the `_capture_qif` text; UTF-8 test: captured encoding `== "utf-8"`, `PCafé\n` in the text re-encoded with it and decoded as UTF-8, trailing `^` |
| `test_write_qif_empty_input_produces_empty_output` | File text `== ""` | Opener call count `== 1`; captured text `== ""` |
| Other two `write_qif` tests of `test_qif_writer_extra.py` | Present and absent line checks on `read_text` output | Identical checks on the captured text |
| `test__open_for_write_uses_builtins_open` | `called["open"] is True` | Same, plus the stub `parent.mkdir` recorded `parents=True`, `exist_ok=True` |
| Two `parse_qfx` tests | Every dict-field assertion | Identical, plus the fake recorded `(False, "utf-8", "ignore")` then `(True, ...)` for `binary`, `encoding`, `errors` |
| `test_read_bytes_reads_exact_file_bytes` | Bytes equal the data | Same through a stub path; the stub recorded mode `"rb"` |
| `test_iter_utf16le_strings_extracts_readable_runs` | `s in outs` | Unchanged; unused parameter removed |
| `test_count_qif_transactions_counts_caret_lines` | `== 3` | Same through a stub path; the stub recorded `("r", "utf-8", "ignore")` |
| `..._when_out_none` | `str` report; `artifacts == []`; four substrings; `transactions by '^' lines: 2` | Identical with stub `qdx` and QIF (`exists()` True); recorder holds no directory and no write |
| `..._when_out_is_file` | Report exists; all artifacts exist; one name has `00000004` | `ensure_dir` got `out.parent`; the report path holds text equal to the returned report; every returned artifact was written through `write_bytes`; one name has `00000004`; call log is directory, artifacts in returned order, report last |
| `..._when_out_is_directory` | Report file exists; report non-empty | `ensure_dir` got the directory; `<dir>/qdx_probe_report.txt` holds non-empty text; report non-empty |

## Stop Conditions

- The executor reports `BLOCKED` only before [P0-T1] (a preflight defect, or a launcher or Poetry environment that cannot start).
- From [P0-T1] on, a failing test outside the expected Phase 0 guard failures, a launcher refusal (`TEST_EXECUTION_POLICY_BLOCKED:`), a coverage run that writes no `artifacts/python/coverage.json`, or absent review templates at [P4-T4] stops execution: the executor checks no further box, records the failure in `FEATURE/evidence/other/execution-stop.<timestamp>.md` with the four fields, and reports it at completion.
- Exit 75 is a queue timeout: re-run after the lock holder finishes. Workers are never reduced.

## Implementation Plan (Atomic Tasks)

### Phase 0 — Baseline Capture

- [x] [P0-T1] Capture static baselines in `FEATURE/evidence/baseline/`: `black-baseline.<timestamp>.md` (Black check over `.`), `ruff-baseline.<timestamp>.md` (Ruff `--no-fix`), `pyright-baseline.<timestamp>.md` (Pyright).
  - Acceptance: each records its exit code and finding count; Black prints `would be left unchanged`, Ruff `All checks passed!`, Pyright `0 errors`, or the difference is recorded as found and not fixed.
- [x] [P0-T2] Run the `Phase 0 baseline`: the launcher pytest suite with `--cov=quicken_helper --cov-branch --cov-report=term-missing`, once; create `SCRATCH/issue-26-coverage.py`, run `--save baseline` and `--summary`, and record `FEATURE/evidence/baseline/pytest-coverage-baseline.<timestamp>.md`.
  - Acceptance: exit 0; `Output Summary:` records passed, failed, and skipped counts, totals as covered/total lines and branches with percentages, and line and branch figures with covered/total branch counts for `qdx_probe.py`, `qfx_to_txns.py`, `qif_loader.py`, `qif_writer.py`, and `quicken_helper/utilities/core_util.py`, plus the per-file table for every file under `quicken_helper/`.
- [x] [P0-T3] Create `SCRATCH/issue_26_fs_guard.py` and run U1, U2, and U3 separately through the launcher with `-p issue_26_fs_guard`, the dotted `--cov=` modules of the selection, `--cov-branch`, and `--cov-report=term-missing`, running `issue-26-coverage.py --save U1` (then `U2`, `U3`) after each run. Record `FEATURE/evidence/regression-testing/fs-guard-fail-before.<timestamp>.md` (`ExpectedExitCode: 1`) and `FEATURE/evidence/baseline/selection-coverage-baseline.<timestamp>.md` (per-module figures of each run).
  - Acceptance: each run exits 1; the failed tests are exactly the 17 reworked tests of `### Guarded Tests`, each with a guard message naming a recorded call; no other test fails. This proves the guard detects real file access (AC-2 fail-before).
- [x] [P0-T4] Record `FEATURE/evidence/baseline/test-collection-baseline.<timestamp>.md` (launcher pytest suite with `--collect-only -q` over the six in-scope files, per-file collected counts) and `FEATURE/evidence/baseline/tmp-path-token-baseline.<timestamp>.md` (`git grep -nE "tmp_path|tmpdir|tempfile"` over the six files); create `SCRATCH/issue-26-ac-checks.py` and record its `--all` run in `FEATURE/evidence/regression-testing/ac-checks-fail-before.<timestamp>.md` (`ExpectedExitCode: 1`).
  - Acceptance: six per-file counts are recorded; the grep lists 39 lines with per-file counts 2, 17, 4, 2, 8, 6; the helper prints at least one FAIL line for each of C1, C2, C4, and C5 to C9.

### Phase 1 — Test Rewrites for qif_loader and qif_writer (no production change)

Task checks: Black and Ruff over the task's file, Pyright, then the launcher pytest suite over the task's file and `SCRATCH/issue-26-ac-checks.py --task <id>`, recorded in `FEATURE/evidence/other/task-check.P<N>-T<M>.<timestamp>.md`. The same form applies to Phases 2 and 3; a production task's selection is its mirrored test file.

- [x] [P1-T1] In `tests/controllers/test_qif_loader_protocol.py`, rework `test_load_transactions_with_stats_returns_stats`: drop `tmp_path`, remove the in-function `ql` and `dataclass` imports, patch `ql.open_for_read` with an annotated fake that records its arguments and returns `io.StringIO` of the unchanged input text, pass `Path("test.qif")`, and apply the `### Assertion Mapping` row.
  - Acceptance: task check exits 0; C0 and C1 print PASS.
- [x] [P1-T2] In `tests/legacy/test_qif_writer.py`, add `_capture_qif(monkeypatch, txns, **kwargs)`: it patches `qw._open_for_write` with a fake accepting `(path, binary=False, *, ensure_parent, newline, encoding, **kwargs)` that builds `io.StringIO(newline=newline)`, records `encoding`, `ensure_parent`, and the call count, captures text in `close()`, and returns the text and the record; rework the four `write_qif` tests to call it on `Path("out.qif")` per the mapping. `_capture_csv` and the CSV tests are unchanged.
  - Acceptance: task check exits 0; C0, C2, and C3 print PASS for this file.
- [x] [P1-T3] In `tests/legacy/test_qif_writer_extra.py`, add the same `_capture_qif` (kept in this file; `tests/` has no importable support module) and rework the three `write_qif` tests per the mapping. The CSV fakes and the CRLF and LF tests are unchanged.
  - Acceptance: task check exits 0; C0, C2, and C3 print PASS for this file (AC-6).
- [x] [P1-T4] In `tests/legacy/test_qif_to_csv_unit.py`, rework `test__open_for_write_uses_builtins_open`: drop `tmp_path`; pass `cast("Path", stub)`, where the stub's `parent.mkdir(*, parents, exist_ok)` records its arguments; keep the `builtins.open` patch and the existing import statement unchanged (moving it would add a `# type: ignore` line, which AC-10 forbids); add the mapping assertions. The `memfs` tests are unchanged.
  - Acceptance: task check exits 0; C0 and C4 print PASS.
- [x] [P1-T5] [phase-gate] Run the Phase 1 gate: Black check, Ruff `--no-fix`, Pyright repository-wide (no architecture or contract stage is defined); unit stage U1 through the launcher with `-p issue_26_fs_guard`, `--cov=quicken_helper.controllers.qif_loader`, `--cov=quicken_helper.legacy.qif_writer`, `--cov-branch`, `--cov-report=term-missing`; then `issue-26-coverage.py --compare U1 --files quicken_helper/controllers/qif_loader.py quicken_helper/legacy/qif_writer.py`. Record `FEATURE/evidence/qa-gates/phase-gate.P1.<timestamp>.md` with the union and its rule.
  - Acceptance: every stage exits 0 in one pass; Black prints `would be left unchanged`; no test fails (the guard flags none of the nine Phase 1 guarded tests); the comparison prints no FAIL line.

### Phase 2 — qfx_to_txns Seam

- [x] [P2-T1] In `quicken_helper/legacy/qfx_to_txns.py`, import `open_for_read` from `quicken_helper.utilities.core_util`; in `parse_qfx`, read the text with `open_for_read(p, binary=False, encoding="utf-8", errors="ignore")` before the `try`, and open the binary handle for `parser_cls.parse` with `open_for_read(p, binary=True)` inside it. No signature, branch, or other behavior changes; existing tests still read real files at this point.
  - Acceptance: task check (U2) exits 0; C5 prints PASS (AC-7).
- [x] [P2-T2] In `tests/legacy/test_qfx_to_txn.py`, rework the two `parse_qfx` tests to patch `qfx.open_for_read` with a recording fake (`io.StringIO(text)` for `binary=False`, `io.BytesIO` for `binary=True`) per the mapping, keeping the fake `ofxparse` modules; add the four `### Guarded Tests` qfx tests, each installing a failing fake `ofxparse` through `monkeypatch.setitem` and setting its `OfxParser` with `monkeypatch.setattr(..., raising=False)`: `""` returns `[]`; an unterminated `<STMTTRN>` block returns `[]`; a non-numeric `TRNAMT` yields amount `"0.00"`; a `FileNotFoundError` raised by the fake propagates.
  - Acceptance: task check exits 0; C0 and C6 print PASS (AC-9 for `parse_qfx`).
- [x] [P2-T3] [phase-gate] Run the Phase 2 gate in the [P1-T5] form with unit stage U2, `--cov=quicken_helper.legacy.qfx_to_txns`, and `--compare U2 --files quicken_helper/legacy/qfx_to_txns.py`; record `FEATURE/evidence/qa-gates/phase-gate.P2.<timestamp>.md`.
  - Acceptance: every stage exits 0 in one pass; no test fails; the comparison prints no FAIL line, including `num_branches` equality.

### Phase 3 — qdx_probe Helpers

- [x] [P3-T1] In `quicken_helper/legacy/qdx_probe.py`, add `ensure_dir`, `write_bytes`, and `write_text` (spec `## API / CLI Surface`) beside `read_bytes`, each with a Google-style docstring stating it is a thin boundary wrapper that propagates `OSError`; in `run_probe`, replace the output-directory `mkdir`, the artifact `write_bytes`, and the report `write_text` calls with the helpers, in the same order.
  - Acceptance: task check (U3) exits 0; C7 prints PASS (AC-7, AC-9 docstrings).
- [x] [P3-T2] In `tests/legacy/test_qdx_probe.py`, add a recording stub path class `_StubPath` used through `cast("Path", stub)` (its `open` returns `io.BytesIO` or `io.StringIO` and records mode, encoding, and errors; `mkdir`, `write_bytes`, and `write_text` record arguments or raise a configured `OSError`); add the eight helper tests of `### Guarded Tests` (spec AC-9); rework the `read_bytes` and `count_qif_transactions` tests per the mapping; remove the unused parameter of `test_iter_utf16le_strings_extracts_readable_runs`; `_mk_qif` stays until [P3-T3] because the unreworked `run_probe` tests still call it.
  - Acceptance: task check exits 0; C0 (scoped to the tests this task reworks or adds) and C8 print PASS.
- [x] [P3-T3] In `tests/legacy/test_qdx_probe.py`, rework the three `run_probe` tests with stub `qdx` and QIF paths, relative output paths (`Path("probe_out")`), and a per-test recorder patched over `qdx.ensure_dir`, `qdx.write_bytes`, and `qdx.write_text` that logs each call in order; remove `_mk_qif`; keep the original input bytes and the three input combinations of spec AC-5, and apply the mapping rows.
  - Acceptance: task check exits 0; C0 (whole file) and C9 print PASS (AC-5).
- [x] [P3-T4] [phase-gate] Run the Phase 3 gate in the [P1-T5] form with unit stage U3, `--cov=quicken_helper.legacy.qdx_probe`, and `--compare U3 --files quicken_helper/legacy/qdx_probe.py`; record `FEATURE/evidence/qa-gates/phase-gate.P3.<timestamp>.md`.
  - Acceptance: every stage exits 0 in one pass; no test fails; the comparison prints no FAIL line, including covered-branch count and `num_branches` equality (the `run_probe` branch outcomes of research Q5 are kept).

### Phase 4 — Final QA Loop and Self-Review

- [x] [P4-T1] Run the final static QC and record `FEATURE/evidence/qa-gates/final-qc-python-static.<timestamp>.md`: Black check, Ruff `--no-fix`, Pyright, each with command, exit code, and finding count.
  - Acceptance: Black prints `would be left unchanged`, Ruff `All checks passed!`, Pyright `0 errors` (AC-10). A failure or rewrite restarts the loop from this task.
- [x] [P4-T2] Run the final pytest gate once: the launcher pytest suite with `-p issue_26_fs_guard --cov=quicken_helper --cov-branch --cov-report=term-missing`; record `FEATURE/evidence/qa-gates/final-qc-pytest.<timestamp>.md` with `Pass type: full`, `Tier: CURRENT`, `Restart reason:`, `Trigger files: none`, `Duration seconds:`, and the counts; then run `issue-26-coverage.py --compare baseline --files all` and the launcher `--collect-only -q` over the six files, and record `FEATURE/evidence/qa-gates/coverage-comparison.<timestamp>.md` (with the greatest `pytest-coverage-baseline.*.md` cited) and `FEATURE/evidence/qa-gates/test-collection.<timestamp>.md`.
  - Acceptance: exit 0, zero failures, and no guarded test flagged (AC-2, AC-11); the comparison prints no FAIL line: totals at or above 64% line and 44% branch, no total or per-file drop under `quicken_helper/` (AC-12); every per-file collected count is at least its [P0-T4] count (AC-3). A failure restarts the loop from [P4-T1].
- [x] [P4-T3] Verify scope and acceptance with `SCRATCH/issue-26-scope-check.sh` (this task creates it and `SCRATCH/issue-26-check-manifest.py`) and record `FEATURE/evidence/qa-gates/scope-and-ac-check.<timestamp>.md`: `git grep -nE "tmp_path|tmpdir|tempfile"` over the six files (AC-1); `git grep -nE "open\(|write_text|read_text|write_bytes|read_bytes|mkdir|touch\(|unlink"` over the six files, each hit in a reworked or added test classified per spec AC-2; `git diff --name-only BASE -- quicken_helper pyproject.toml poetry.lock` and `git status --porcelain -- quicken_helper pyproject.toml poetry.lock` (AC-7, AC-8); `git diff BASE -U0 -- quicken_helper tests` filtered for added lines holding `# noqa` or `# type: ignore` (AC-10); `git diff --name-only BASE -- tests/gui_viewers/test_merge_tab.py` and `git status --porcelain -- tests` (AC-13, no new test file); `SCRATCH/issue-26-check-manifest.py` intersecting the keys of `files` in `.push-down-manifest.json` with the diff and porcelain paths (AC-14); logical line counts of every changed file under `quicken_helper/` and `tests/` (AC-15); `SCRATCH/issue-26-ac-checks.py --all`.
  - Acceptance: the AC-1 `git grep` exits 1 (no match) and every hit of the AC-2 `git grep` in a reworked or added test is classified; the `quicken_helper` list is exactly `quicken_helper/legacy/qdx_probe.py` and `quicken_helper/legacy/qfx_to_txns.py` and no `pyproject.toml` or `poetry.lock` entry appears; the suppression filter prints nothing; the `test_merge_tab.py` diff prints nothing and porcelain shows no `??` line under `tests`; the manifest intersection is empty; every count is at most 800; the helper prints no FAIL line.
- [x] [P4-T4] Self-review: walk the policy-audit, code-review, and feature-audit templates under `SCRATCH/templates/` (`.dev/templates/policy_audit/` does not exist in this repository; absent templates are a `## Stop Conditions` stop) against the diff from `BASE` plus working-tree changes, and write `FEATURE/evidence/qa-gates/self-review.<timestamp>.md` with one PASS, FAIL, or N/A row per checklist item, the AC-1 to AC-16 status (AC-16 pending orchestrator at S9), and the `### Assertion Mapping` check against the diff (AC-4).
  - Acceptance: no FAIL row; a FAIL is fixed, the loop re-runs from [P4-T1], and the self-review is rewritten.

## Acceptance Criteria Traceability

| AC | Implementing task(s) | Failing check |
|---|---|---|
| AC-1 | [P1-T1] to [P1-T4], [P2-T2], [P3-T2], [P3-T3] | [P4-T3] grep; C0 |
| AC-2 | Same as AC-1 | Guard flags in [P1-T5], [P2-T3], [P3-T4], [P4-T2] (fail-before [P0-T3]); [P4-T3] classification |
| AC-3 | All test tasks | [P4-T2] against [P0-T4] |
| AC-4 | All test tasks; `### Assertion Mapping` | C0 assert counts; C1 to C4, C6, C9; [P4-T4] |
| AC-5 | [P3-T3] | C9; U3 covered-branch comparison [P3-T4], [P4-T2] |
| AC-6 | [P1-T2], [P1-T3] | C2, C3; U1 run [P1-T5] |
| AC-7 | [P2-T1], [P3-T1] | C5, C7; [P4-T3] lists; Pyright [P4-T1] |
| AC-8 | All tasks (scope) | [P4-T3] |
| AC-9 | [P2-T2], [P3-T1], [P3-T2] | C6, C7, C8; [P2-T3], [P3-T4] runs |
| AC-10 | All tasks | [P4-T1]; [P4-T3] suppression filter |
| AC-11 | All tasks | [P4-T2] |
| AC-12 | All tasks | Phase comparisons; [P4-T2] `--compare baseline --files all` |
| AC-13, AC-14, AC-15 | All tasks (scope) | [P4-T3] |
| AC-16 | Orchestrator-owned at S9 (`gh pr checks` on the pull-request head) | CI checks named in spec AC-16 |

Spec rules without an AC number: the helpers add no branch (C7, `num_branches` equality); the text read stays outside the `try` (C5; the missing-file test fails if it moves inside); artifacts and report keep their order (the [P3-T3] call-log assertion); no `pathlib.Path` patch, no `pyfakefs`, and no in-function module re-import (C0); no new dependency ([P4-T3] `pyproject.toml` and `poetry.lock`); the stream-parity seeded condition is not applicable because no second entry point is added.

## Pre-Mortem

- Review checklists: reviewers check docstrings (C7), suppressions ([P4-T3]), and assertion strength (`### Assertion Mapping`, C0 assert counts); [P4-T4] walks the three templates. `qdx_probe.py` stays below the 85%/75% defaults before and after; the `CLAUDE.md` thresholds govern under the threshold-precedence rule.
- Coverage: the branch margin is one covered branch; each phase compares its modules with the Phase 0 selection run, and [P4-T2] compares totals, covered branch counts, and every file under `quicken_helper/` with the `Phase 0 baseline`.
- Mirror parity: not applicable; no `.claude/`, `.agents/`, `.codex/`, `.github/`, or `extensions/` file and no fact of the execution-environment brief changes ([P4-T3] manifest check).
- File size: projections in research Q5 are below 500 logical lines; [P4-T3] asserts at most 800.
- Test isolation: one `pytest -n auto` run through the launcher per gate, re-run only after a fix; fakes and recorders are per test through `monkeypatch`; no module re-import; the guard detects real file access.
- CI-only behavior: CI runs pytest on Windows; the guard plugin is local only; the Linux `memfs` `MEM:` behavior is pre-existing and a Non-Goal; stub output paths are relative, so no drive-letter path is introduced.
- Evidence: every artifact is under `FEATURE/evidence/<kind>/` with the four fields; expected failures carry `ExpectedExitCode: 1`; the spec's non-canonical paths are replaced (see `## Execution Terms`).

## Open Questions / Notes

- Spec AC-9 says the non-numeric `TRNAMT` case yields amount `0.0`; `_tx` formats it as the string `"0.00"`, which the test asserts.
- The retained `_open_for_write` in-function import in `tests/legacy/test_qif_to_csv_unit.py` is the one exception to the no-re-import constraint, because moving it adds a suppression line that AC-10 forbids; it imports a function and runs only within that test.
- The full runs of [P0-T2] and [P4-T2] use `--cov=quicken_helper`, the dotted form of the `[tool.coverage.run]` source in `pyproject.toml`, which measures the same population as the bare `--cov` of `CLAUDE.md` `## Toolchain`.
