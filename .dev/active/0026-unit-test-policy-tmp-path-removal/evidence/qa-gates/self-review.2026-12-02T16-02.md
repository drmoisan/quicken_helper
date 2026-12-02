# Self-Review (issue #26, [P4-T4])

Timestamp: 2026-12-02T16-02
Command: walk of SCRATCH/templates/policy-audit.yyyy-MM-ddTHH-mm.md, SCRATCH/templates/code-review.yyyy-MM-ddTHH-mm.md, and SCRATCH/templates/feature-audit.yyyy-MM-ddTHH-mm.md against `git diff 11f97486dbd86608b293208d17339d391cc376fb` (BASE) plus working-tree changes at head `faa5fd4d6761eabf4f7aeeeb4d385eb6a5e29ef9` (uncommitted)
EXIT_CODE: 0
Output Summary: 0 FAIL rows. The diff covers 8 files (2 production, 6 test; 639 insertions, 98 deletions). Every applicable checklist item is PASS. Items for languages not in scope, and CI-only items, are N/A. AC-1 to AC-15 are PASS on the working tree; AC-16 is pending the orchestrator at S9. The `### Assertion Mapping` check against the diff matches every row.

## Policy Audit Template

| Section | Item | Status | Evidence |
|---|---|---|---|
| 1.1 | Independence | PASS | Fakes and recorders are created per test and installed through `monkeypatch`; no module re-import and no shared mutable state. 429 passed under `-n auto` (`final-qc-pytest.2026-12-02T16-00.md`). |
| 1.1 | Isolation | PASS | Each added test targets one helper or one `parse_qfx` path; each reworked test keeps its original single behavior. |
| 1.1 | Fast execution | PASS | Full suite 7 s; U3 selection 2.51 s. |
| 1.1 | Determinism | PASS | No wall clock, randomness, or real file system; the guard plugin flagged no guarded test in the final run. |
| 1.1 | Readability | PASS | Descriptive `test_...` names and a docstring on each added test, stub, and recorder. |
| 1.2 | Baseline coverage documented | PASS | `evidence/baseline/pytest-coverage-baseline.2026-12-02T15-41.md`: 64.29% lines, 44.13% branches. |
| 1.2 | No coverage regression | PASS | `coverage-comparison.2026-12-02T16-00.md`: 64.43% lines, 44.21% branches; 0 FAIL across every file under `quicken_helper/`. |
| 1.2 | Changed files meet thresholds | PASS | Thresholds are the `CLAUDE.md` 64% line / 44% branch figures. `qdx_probe.py` is at 75.51% / 62.50% and `qfx_to_txns.py` at 97.70% / 85.00%. Under threshold precedence, the 85%/75% defaults do not govern. |
| 1.2 | New code coverage | PASS | The three new helpers and their call sites are covered (6 new lines covered, no new branch); the `qfx_to_txns` import and both `open_for_read` blocks are covered. |
| 1.2 | Comprehensive coverage | PASS | `ensure_dir`, `write_bytes`, and `write_text` have 2 to 3 tests each; `parse_qfx` has 6 tests. |
| 1.2 | Positive flows | PASS | Helper valid-input tests; the two `parse_qfx` field tests; the three `run_probe` combinations. |
| 1.2 | Negative flows | PASS | Malformed QFX: an unterminated `<STMTTRN>` returns `[]`, and a non-numeric `TRNAMT` gives `"0.00"`. |
| 1.2 | Edge cases | PASS | Empty `b""` and `""` writes; empty QFX text; UTF-8 `Café`. |
| 1.2 | Error handling | PASS | `OSError` propagation for each of the three helpers; `FileNotFoundError` propagation in `parse_qfx`. |
| 1.2 | Concurrency | N/A | No concurrent code is changed. |
| 1.2 | State transitions | N/A | No stateful component is changed. |
| 1.3 | Clear failure messages | PASS | Exact-equality assertions on recorded calls; messages on the key assertions (for example `"out=None must create no directory and write nothing"`). |
| 1.3 | Arrange-Act-Assert | PASS | Tests set up stubs and patches, make one call, then assert. |
| 1.3 | Document intent | PASS | Docstrings state the scenario and the expected outcome. |
| 1.4 | Avoid external dependencies | PASS | No network, no process, no real file I/O in any reworked or added test (classified in `scope-and-ac-check.2026-12-02T16-01.md`). |
| 1.4 | Use mocks/stubs | PASS | Mocks used: `_StubPath`, `_ProbeIoRecorder`, the `open_for_read` fakes, `_capture_qif`, and the `ofxparse` fake (`_FailingParser`). |
| 1.4 | Environment stability | PASS | No temporary files; `tmp_path`, `tmpdir`, and `tempfile` are absent (AC-1). |
| 1.5 | Pre-submission review | PASS | This document. |
| 2.1 | Objective, plan read, plan documented | PASS | `spec.md`, `user-story.md`, and `plan.2026-12-02T10-05.md`. |
| 2.2 | Simplicity, reusability, extensibility, separation of concerns | PASS | Each helper is a one-statement boundary wrapper. `qfx_to_txns` reuses the existing `core_util.open_for_read`. I/O now sits behind patchable module functions. |
| 2.3 | Cohesive modules | PASS | The helpers sit beside `read_bytes` in `qdx_probe.py`. |
| 2.3 | At or below 800 lines | PASS | Maximum 443 (`test_qif_writer.py`); no file is at or above 700. |
| 2.3 | Public vs internal | PASS | The three helpers are public by plan (spec `## API / CLI Surface`); no existing signature changed (C5, C7). |
| 2.3 | No circular dependencies | PASS | The new import is `legacy.qfx_to_txns` -> `utilities.core_util`; `core_util` does not import `legacy`. |
| 2.4 | Names, docstrings, comments | PASS | Each helper has a Google-style docstring with `Args:`, `Returns:`, and `Raises:` (C7); comments state why, such as why the text read stays outside the `try` in `parse_qfx`. |
| 2.5 | Formatting / linting / type checking / testing / single pass / reporting | PASS | `final-qc-python-static.2026-12-02T15-59.md` (Black 0, Ruff 0, Pyright 0) and `final-qc-pytest.2026-12-02T16-00.md` (exit 0); one clean pass. |
| 2.6 | Summarize, design choices, docs, next steps | PASS | Recorded in the plan and evidence; next step is the orchestrator commit, pull request, and S9 CI gate. |
| 3A.1 | Black, Ruff, Pyright, Pytest | PASS | As in 2.5. |
| 3A.2 | Strong typing | PASS | Every new function and test is annotated; one `Any`, in `_capture_qif(**kwargs: Any)`, forwards keyword arguments to `write_qif`. Pyright strict reports 0 errors. |
| 3A.2 | Dataclasses / Protocols / utility classes | N/A | No value object, interface, or utility class is added. |
| 3A.3 | Specific exceptions / logging / invariants | PASS | The helpers propagate `OSError` unchanged; no `print`; no new broad catch. |
| 3B, 3C, 3D, 4B | PowerShell, Bash, JSON | N/A | No such file is in the diff. |
| 4A | Pytest, coverage, focused tests, mocking sparingly, organization, naming, toolchain | PASS | Mirrored test files only; `monkeypatch` at the import location used by the unit (`ql.open_for_read`, `qw._open_for_write`, `qfx.open_for_read`, `qdx.ensure_dir`/`write_bytes`/`write_text`); launcher-only runs. |
| Temporary artifacts | Cleanup | PASS | Helper scripts live only under SCRATCH; no script was added to the repository. |
| CI Cross-check | CI rows | N/A | Orchestrator-owned at S9 (AC-16). |

## Code Review Template

| Check | Status | Evidence |
|---|---|---|
| Findings: Blocker or Major | PASS | None found. |
| Findings: file-size Warning (at or above 700) | PASS | None. |
| Python typing and API | PASS | Three additive public helpers; no signature change (C5, C7 signature `ast.dump` equality). |
| Error handling | PASS | The missing-file path of `parse_qfx` still raises before the `try` (test `FileNotFoundError` propagation). |
| No secrets in code | PASS | Inspection of the diff. |
| No unsafe subprocess or command construction | PASS | None added. |
| Input validation at boundaries | N/A | No new input boundary; the helpers pass the arguments through unchanged. |
| Configuration / path handling | PASS | Test paths are relative (`Path("probe_out")`, `Path("out.qif")`, `Path("test.qif")`); no drive-letter path. |
| Determinism / isolation / speed / diagnostics | PASS | As in policy section 1.1. |
| Research log | N/A | No external research required. |

## Feature Audit Template: Acceptance Criteria

| AC | Status | Evidence |
|---|---|---|
| AC-1 | PASS | `scope-and-ac-check.2026-12-02T16-01.md`: grep exit 1. |
| AC-2 | PASS | Every hit classified (`scope-and-ac-check.2026-12-02T16-01.md`); the final guarded run recorded 0 guard messages (`final-qc-pytest.2026-12-02T16-00.md`); fail-before recorded in `regression-testing/fs-guard-fail-before.2026-12-02T15-43.md`. |
| AC-3 | PASS | `test-collection.2026-12-02T16-00.md`: 7/20/9/6/8/7 against 7/12/5/6/8/7. |
| AC-4 | PASS | Assertion Mapping check below. |
| AC-5 | PASS | The three `run_probe` combinations and their assertions are in `tests/legacy/test_qdx_probe.py`; covered branches 50 -> 50 and `num_branches` 80 -> 80. |
| AC-6 | PASS | Checked at [P1-T5]; still passing in the final run. |
| AC-7 | PASS | The diff adds only the three new `def` lines under `quicken_helper/`; C5 and C7 pass; Pyright 0. |
| AC-8 | PASS | The `quicken_helper` diff lists exactly the two files; no `pyproject.toml` or `poetry.lock` change. |
| AC-9 | PASS | Eight helper tests and four `parse_qfx` tests; C6, C7, C8 PASS; the non-numeric `TRNAMT` amount is the formatted `"0.00"` (value 0.0). |
| AC-10 | PASS | Static QC clean; the suppression filter printed nothing. |
| AC-11 | PASS | Final launcher run exit 0, 429 passed. |
| AC-12 | PASS | `coverage-comparison.2026-12-02T16-00.md`: 0 FAIL. |
| AC-13 | PASS | The `test_merge_tab.py` diff is empty. |
| AC-14 | PASS | Manifest intersection `none`. |
| AC-15 | PASS | Maximum 443 logical lines. |
| AC-16 | Pending | Orchestrator at S9 (CI on the pull-request head). |

## Assertion Mapping Check (AC-4) Against the Diff

| Mapping row | Status | Diff evidence |
|---|---|---|
| `test_load_transactions_with_stats_returns_stats` | PASS | `lines_read > 0` -> `lines_read == 3` (tightened); `open_calls` assertion added; the other four assertions are unchanged lines. |
| Four `write_qif` tests (`test_qif_writer.py`) | PASS | The substring and order checks are unchanged lines run on `_capture_qif` text. The UTF-8 test adds `encoding == "utf-8"` and keeps `"PCafé\n" in text` and the trailing `^` on the re-encoded and decoded text. |
| `test_write_qif_empty_input_produces_empty_output` | PASS | `read_text(...) == ""` -> `record["calls"] == 1` and `captured == ""`. |
| Other two `write_qif` tests (`test_qif_writer_extra.py`) | PASS | The present and absent line checks are unchanged and run on the captured text. |
| `test__open_for_write_uses_builtins_open` | PASS | `called["open"] is True` kept; `mkdir_calls == [(True, True)]` added. |
| Two `parse_qfx` tests | PASS | Dict-field assertions unchanged; `calls == [(False, "utf-8", "ignore"), (True, None, None)]` added to each. |
| `test_read_bytes_reads_exact_file_bytes` | PASS | Equality kept through `cast("Path", stub)`; `open_calls == [("rb", None, None)]` added. |
| `test_iter_utf16le_strings_extracts_readable_runs` | PASS | Assertion unchanged; parameter removed (C8). |
| `test_count_qif_transactions_counts_caret_lines` | PASS | `== 3` kept through a stub; `("r", "utf-8", "ignore")` recorded. |
| `..._when_out_none` | PASS | All original assertions unchanged; `recorder.log == []` added. |
| `..._when_out_is_file` | PASS | The `exists()` checks are replaced by `dirs == [out_txt.parent]`, `files[out_txt] == report`, every artifact bytes in `files`, and the full call-log order. The `00000004` assertion is kept. |
| `..._when_out_is_directory` | PASS | `out_dir in recorder.dirs`; the report file holds non-empty `str`; the report non-empty assertion is kept. |

No original assertion was removed without an equal or stronger replacement.
