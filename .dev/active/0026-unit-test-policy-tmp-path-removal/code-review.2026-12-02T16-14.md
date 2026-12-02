# Code Review: Unit-Test Policy tmp_path Removal (#26)

---

**Review Date:** 2026-12-02
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0026-unit-test-policy-tmp-path-removal`
**Feature Folder Selection Rule:** the only active folder whose suffix matches issue 26 in the branch name
**Base Branch:** `origin/main` (`11f97486dbd86608b293208d17339d391cc376fb`)
**Head Branch:** `feature/unit-test-policy-tmp-path-removal-26` (`818a5c1c3292c06108df80dfe828453b19b687e2`, pull request #27)
**Review Type:** Initial review

---

## Executive Summary

The branch changes 8 Python files (2 production, 6 test) and 39 Markdown files in the feature folder and `.dev/potential/`. It removes every `tmp_path` use from the six in-scope test files and replaces real file I/O with in-memory fakes installed through `monkeypatch` at the import location of each unit under test. Evidence reviewed: the full branch diff, the base version of every reworked test, `quicken_helper/utilities/core_util.py` and `quicken_helper/legacy/qif_writer.py` (the real openers the fakes stand in for), the final-QC and coverage artifacts, `artifacts/python/coverage.json`, and CI run 46922932208 (confirmed with `gh pr checks 27` and `gh run view 46922932208 --log`).

**What changed:**
- `quicken_helper/legacy/qfx_to_txns.py`: `parse_qfx` reads text with `open_for_read(p, binary=False, encoding="utf-8", errors="ignore")` outside the `try` and opens the binary handle with `open_for_read(p, binary=True)` inside it. `open_for_read` resolves to `open(path, "r"|"rb", **kwargs)`, which is the same call `Path.read_text(encoding=..., errors=...)` and `Path.open("rb")` make, including the default universal-newline mode. A missing file still raises `FileNotFoundError` before the `ofxparse` attempt.
- `quicken_helper/legacy/qdx_probe.py`: adds `ensure_dir`, `write_bytes`, and `write_text`, each one statement with a Google-style docstring; `run_probe` calls them at the three former `Path` call sites in the same order with the same arguments (`parents=True, exist_ok=True`; raw bytes; `encoding="utf-8"`).
- Six test files: recording fakes and stub path objects replace `tmp_path`; 12 tests added for the new seams.

**Top 3 risks:**
1. The text-mode fakes (`io.StringIO(text)`) use `newline="\n"` semantics, while the real `open(..., "r")` translates `\r\n` to `\n`. Every current input uses `\n` only, so results are equivalent; a future test with CRLF input would not reflect production behavior unless the fake is built with `newline=None`.
2. `_capture_qif` is duplicated verbatim in `tests/legacy/test_qif_writer.py` and `tests/legacy/test_qif_writer_extra.py`; a change to the `_open_for_write` signature must be applied in both places.
3. The branch coverage margin above the 44% floor is two covered branches (595 against 593 required); later changes to these tests remain sensitive to that margin.

**PR readiness recommendation:** **Go** — no Blocker or Major finding; production seams preserve behavior, every original assertion is kept or tightened, and CI at the reviewed head is green.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `tests/legacy/test_qdx_probe.py`, `tests/legacy/test_qfx_to_txn.py` | `_StubPath.open` (text branch); `_make_fake_open_for_read` | Text-mode fakes return `io.StringIO(text)`, whose default `newline="\n"` performs no newline translation; the real `open(path, "r")` uses universal newlines and turns `\r\n` into `\n`. | When a CRLF-input case is added, build the fake with `io.StringIO(text, newline=None)` so it matches the real opener. No change is required for the current inputs. | A fake whose newline behavior differs from the real opener can hide a CRLF-handling defect in `count_qif_transactions` or the `parse_qfx` fallback scan. | Inputs in all reworked and added tests contain `\n` only (diff inspection); `core_util.open_for_read` lines 56-58. |
| Info | `tests/legacy/test_qif_writer.py`, `tests/legacy/test_qif_writer_extra.py` | `_capture_qif` | The helper is duplicated verbatim in two files. | Move it to a shared test-support module if one is introduced under `tests/`. | Duplication increases the maintenance cost of a signature change; the spec requires the helper to stay test-local because `tests/` has no support module, so this is not a defect of this branch. | Spec `## Implementation Strategy`; plan [P1-T3]. |
| Info | `tests/legacy/test_qif_writer.py`, `tests/legacy/test_qif_writer_extra.py` | `_capture_qif` record | `ensure_parent` and `newline` are recorded by the fake but no test asserts them. | Optional: assert `record["ensure_parent"] is True` and `record["newline"] == "\n"` in one default-argument test. | The base tests asserted neither, so no assertion was lost; an added check would pin the defaults passed by `write_qif`. | Base versions via `git show origin/main:tests/legacy/test_qif_writer.py`. |
| Info | `tests/legacy/test_qdx_probe.py` | `test_run_probe_writes_txt_inside_dir_when_out_is_directory` | The directory case asserts `out_dir in recorder.dirs`, while the `.txt` case asserts the exact ordered call log. | Optional: assert `recorder.dirs == [out_dir]` for symmetry. | The current assertion satisfies AC-5 and is stronger than the base `report_file.exists()` check. | Diff of `tests/legacy/test_qdx_probe.py`. |
| Info | `tests/legacy/test_qfx_to_txn.py` | `test_parse_qfx_non_numeric_trnamt_yields_zero_amount` | Spec AC-9 says amount `0.0`; the test asserts the string `"0.00"`, which is what `_tx` returns. | None; the plan `## Open Questions / Notes` records the mapping. | The assertion matches the real output format. | Plan line 181. |

No Blockers or Major findings. No covered file is at or above 700 logical lines, so no file-size Warning applies.

---

## Implementation Audit

### Python implementation audit (if applicable)

#### What changed well

- Seams are the smallest possible: one-statement module-level functions or reuse of the existing `open_for_read`. No `pathlib.Path` patching, no `pyfakefs`, no new dependency.
- Fakes match the real call shapes. The `_capture_qif` fake accepts `(path, binary=False, *, ensure_parent=True, newline="\n", encoding="utf-8", **kwargs)`, the same signature and defaults as `qif_writer._open_for_write` (lines 167-175), and builds `io.StringIO(newline=newline)` from the received `newline`. The `open_for_read` fakes accept `(path, binary=False, **kwargs)`, matching `core_util.open_for_read`, and accept the keyword form `path=` used by `qif_loader`.
- Assertion strength compared with base, test by test:
  - Loader test: `lines_read > 0` tightened to `== 3`; the opener call (path, text mode, `encoding="utf-8"`, `errors="replace"`) is now asserted.
  - Seven `write_qif` tests: every substring and order check is unchanged and runs on the captured text. The UTF-8 test asserts the opener encoding is `"utf-8"` and that the round-tripped text contains `PCafé\n`. The empty-input test asserts one opener call and `""`.
  - `_open_for_write` test: `called["open"] is True` kept; `parent.mkdir(parents=True, exist_ok=True)` now asserted.
  - `parse_qfx` tests: every dict-field assertion kept; both open calls and their arguments asserted.
  - `read_bytes` and `count_qif_transactions`: value assertions kept; open mode, encoding, and errors asserted.
  - `run_probe`: `out=None` keeps all five report assertions and adds "no write"; `.txt` replaces existence checks with checks that the report text equals the returned report and each artifact was written as bytes, plus the ordered call log; directory case replaces existence with non-empty written text.
- No test asserts only against its own fake without exercising production code: each helper test calls the real helper with a stub path, and each `run_probe` and `parse_qfx` test runs the real function body.

#### Typing and API notes

- New public API: `ensure_dir(path: Path) -> None`, `write_bytes(path: Path, data: bytes) -> None`, `write_text(path: Path, text: str) -> None`. Existing `def` lines are unchanged (diff inspection); callers `gui_viewers/convert_tab.py`, `gui_viewers/probe_tab.py`, and `qdx_probe.main` are unchanged.
- Stubs pass through `cast("Path", stub)`; the quoted form is required by Ruff TC006 (execution stop and plan correction recorded). No `# noqa` or `# type: ignore` added.
- `Any` is used for `**kwargs` forwarded to `write_qif` in the two test helpers, with a comment; acceptable in test code.

#### Error handling and logging

- Exception propagation is unchanged: the helpers add no `try`; the `parse_qfx` text read remains outside the `try`, and `test_parse_qfx_propagates_file_not_found_from_open_for_read` locks that in by asserting only the text read is attempted.
- The import of `quicken_helper.utilities.core_util` loads `quicken_helper/utilities/__init__.py`, which defines the logging dictionary but does not call `dictConfig`; no import-time side effect is added to `qfx_to_txns`.

---

## Test Quality Audit

The final gate ran 429 tests (417 at baseline, +12 added) with no failure. The executor's guard plugin wrapped the file-system entry points of `builtins`, `io`, and `os` for the 29 guarded tests; it flagged all 17 reworked tests at baseline and none at final QC, which shows the reworked tests no longer reach the file system. The reviewer independently confirmed no `tmp_path`, `tmpdir`, or `tempfile` token remains in the six files and that every output path in the reworked tests is relative and never created.

### Reviewed test and QA artifacts

- `tests/legacy/test_qdx_probe.py` — helper tests (valid, empty, error) and the three AC-5 `run_probe` combinations; stub paths and per-test recorder.
- `tests/legacy/test_qfx_to_txn.py` — two reworked and four added `parse_qfx` tests with a deterministic failing `ofxparse` module.
- `tests/legacy/test_qif_writer.py`, `tests/legacy/test_qif_writer_extra.py` — `write_qif` tests through `_capture_qif`; CSV CRLF and LF tests unchanged (`git diff` shows no change to `_capture_csv*` or the two CSV tests).
- `tests/legacy/test_qif_to_csv_unit.py` — `_open_for_write` test with a stub parent; `memfs` tests unchanged (spec Non-Goal).
- `tests/controllers/test_qif_loader_protocol.py` — loader stats test through a fake `open_for_read`.
- `evidence/regression-testing/fs-guard-fail-before.2026-12-02T15-43.md` — fail-before proof for AC-2.
- `evidence/qa-gates/coverage-comparison.2026-12-02T16-00.md` — `0 FAIL` per-file comparison against the `Phase 0 baseline`.
- `evidence/qa-gates/test-collection.2026-12-02T16-00.md` — per-file collected counts at or above Phase 0.

### Quality assessment prompts

- **Determinism:** no clock, randomness, or file system; `ofxparse` availability neutralized through `monkeypatch.setitem(sys.modules, ...)`.
- **Isolation:** one behavior per test; fakes are per test.
- **Speed:** 429 tests in 11.70 s on CI.
- **Diagnostics:** list-equality assertions on recorders print the full recorded calls; key assertions carry messages.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | Diff inspection; no credential or token literal. |
| No unsafe subprocess or command construction | N/A | No subprocess use in the diff. |
| Input validation at boundaries | ✅ PASS | Boundary behavior unchanged: the same `open` mode, `encoding`, and `errors` arguments reach the operating system as at base. |
| Error handling remains explicit | ✅ PASS | No handler added; `OSError` and `FileNotFoundError` propagate as at base. |
| Configuration / path handling is safe | ✅ PASS | `pyproject.toml`, `poetry.lock`, and `.push-down-manifest.json` unchanged; derived output paths in `run_probe` unchanged. |

---

## Research Log

No external research was required. Behavioral equivalence of the `parse_qfx` seam was established by reading `core_util.open_for_read` (`open(path, mode, **kwargs)`) and comparing it with the documented behavior of `Path.read_text` and `Path.open`, which call `open` with the same mode, encoding, errors, and default newline.

---

## Verdict

The change is ready for normal PR flow. The production seams preserve encoding, `errors=`, binary mode, call order, and exception propagation, and no public signature changes. Each reworked test keeps every original assertion or a stronger equivalent, no reworked or added test touches the real file system, and coverage rose against the `Phase 0 baseline` (64.43% line, 44.21% branch). The one Minor finding concerns a latent difference in newline translation between the text-mode fakes and the real opener; it does not affect any current test and needs no change on this branch.
