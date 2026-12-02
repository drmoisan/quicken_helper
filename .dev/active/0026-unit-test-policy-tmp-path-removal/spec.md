# unit-test-policy-tmp-path-removal — Spec

- **Issue:** #26
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-02
- **Status:** Ready for planning
- **Version:** 0.2
- **Research (design of record):** `.dev/active/0026-unit-test-policy-tmp-path-removal/research/2026-12-02T15-30-tmp-path-removal-research.md`

## Overview

`.claude/rules/general-unit-test.md` prohibits the creation and use of temporary files in tests. Six non-GUI test files still write through the pytest `tmp_path` fixture. Use counts are from the issue #22 research, Q7, and agree with research `## Numeric Derivation Evidence` N1 of this feature:

- `tests/controllers/test_qif_loader_protocol.py` (2 uses)
- `tests/legacy/test_qdx_probe.py` (17 uses)
- `tests/legacy/test_qfx_to_txn.py` (4 uses)
- `tests/legacy/test_qif_to_csv_unit.py` (2 uses)
- `tests/legacy/test_qif_writer.py` (8 uses)
- `tests/legacy/test_qif_writer_extra.py` (6 uses)

These six files are the **in-scope test files** referred to throughout this spec.

The feature changes two production modules and six test files:

- Production: `quicken_helper/legacy/qfx_to_txns.py` and `quicken_helper/legacy/qdx_probe.py`.
- Tests: the six in-scope test files listed above.

`quicken_helper/controllers/qif_loader.py` and `quicken_helper/legacy/qif_writer.py` are not changed; their tests use the module-level I/O boundaries those modules already have.

The legacy tracking documents for this work (`docs/agent-f-work.agent.md` to `docs/agent-i-work.agent.md` and `docs/UNIT_TEST_POLICY_VIOLATIONS.md`) were archived by issue #22, so issue #26 is the open record.

`tests/gui_viewers/test_merge_tab.py` (3 uses) is deferred: the owner has decided to replace the Tk interface, so the file is not reworked now. When it is next modified, it must end at 800 logical lines or fewer (it is above the 800-line hard limit today).

## Behavior

Design pattern (research Q2): file-system access in each unit goes through a module-level boundary that tests replace at the import location of the unit under test with `monkeypatch.setattr`. The body of a boundary function is tested by replacing the object it delegates to (`builtins.open` or a stub path object).

| Unit | Production change | Test approach |
|---|---|---|
| `qif_loader.load_transactions_with_stats` | None | Patch `ql.open_for_read` with a fake that returns a context-manager-capable `io.StringIO`. |
| `qif_writer.write_qif` | None | Patch `qw._open_for_write` with a QIF-specific capturing fake that accepts `(path, binary=False, *, ensure_parent, newline, encoding, **kwargs)`, builds `io.StringIO(newline=<received newline>)`, records `encoding` and `ensure_parent`, and captures the text in `close()`. |
| `qif_writer._open_for_write` | None | Keep `builtins.open` patched; pass a stub path whose `parent.mkdir` records `parents` and `exist_ok`. |
| `qfx_to_txns.parse_qfx` | Both reads go through `open_for_read` from `quicken_helper.utilities.core_util`: the text read with `binary=False, encoding="utf-8", errors="ignore"` (outside the `try`), the binary read with `binary=True` (inside the `try`). | Patch `qfx.open_for_read` with a fake that returns `io.StringIO(text)` for `binary=False` and `io.BytesIO(data)` for `binary=True` and records `binary`, `encoding`, and `errors`. The fake `ofxparse` modules stay as they are. |
| `qdx_probe.read_bytes`, `qdx_probe.count_qif_transactions` | None | Pass a stub path object (`cast(Path, stub)`) whose `open` returns `io.BytesIO` or `io.StringIO` and records the mode, encoding, and errors arguments. |
| `qdx_probe.run_probe` | New public helpers `ensure_dir(path)`, `write_bytes(path, data)`, `write_text(path, text)`, called at the output-directory creation, artifact write, and report write sites. | Stub `qdx` and `qif` paths; patch `qdx.ensure_dir`, `qdx.write_bytes`, and `qdx.write_text` with a per-test in-memory recorder. |

Each reworked test keeps its Arrange inputs and every original assertion, mapped to an in-memory equivalent (research Q3 and Q4). The plan carries an old-assertion to new-assertion table per reworked test.

## Inputs / Outputs

- Inputs: unchanged. `parse_qfx` still accepts `Path | str`; `run_probe` still accepts `qdx: Path`, `qif: Path | None = None`, `out: Path | None = None`.
- Outputs: unchanged. `run_probe` writes the same artifacts (`zlib_{off:08X}.bin`) and report file (UTF-8) to the same derived paths, in the same order, and returns the same `tuple[str, list[Path]]`.
- Config keys and defaults: none added.
- Versioning or backward-compatibility constraints: no public signature changes; every existing caller (`quicken_helper/gui_viewers/convert_tab.py`, `quicken_helper/gui_viewers/probe_tab.py`, `quicken_helper/controllers/data_session.py`, `quicken_helper/controllers/io_service.py`, `quicken_helper/gui_viewers/merge_tab.py`, `qdx_probe.main`) works without modification.

## API / CLI Surface

New public functions in `quicken_helper/legacy/qdx_probe.py`, each with a Google-style docstring:

- `ensure_dir(path: Path) -> None` — calls `path.mkdir(parents=True, exist_ok=True)`.
- `write_bytes(path: Path, data: bytes) -> None` — calls `path.write_bytes(data)`.
- `write_text(path: Path, text: str) -> None` — calls `path.write_text(text, encoding="utf-8")`.

Contracts: each helper is a thin boundary wrapper, adds no branch, and propagates any `OSError` raised by the path object. No CLI flag changes.

## Data & State

- Data transformations and invariants: unchanged. `parse_qfx` decodes text exactly as `Path.read_text(encoding="utf-8", errors="ignore")` did (the same `open` call), and a missing file still raises before the `ofxparse` attempt.
- Caching or persistence details: none.
- Migration or backfill requirements: none.

## Constraints & Risks

- Production seams stay backward compatible with existing callers.
- The writer tests depend on newline handling; the capturing fake must build `io.StringIO(newline=...)` from the received `newline` argument. The CSV CRLF and LF tests in `tests/legacy/test_qif_writer_extra.py` already run in memory and are not changed.
- Branch coverage margin: the Phase 0 figures of issue #22 (`.dev/active/0022-harness-baseline-integration/evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`) are 594 of 1346 branches covered, against 593 required by the 44% floor. Losing two covered branch outcomes fails `Enforce Python coverage thresholds`. The reworked `run_probe` and `parse_qfx` tests must keep every input variant listed in research Q5.
- `qdx_probe.py` is below the 85% line and 75% branch defaults before and after the change; the `CLAUDE.md` thresholds govern under the threshold-precedence rule.
- `tests/gui_viewers/test_merge_tab.py` replaces the `qif_writer` and `qif_loader` modules in `sys.modules`; reworked tests use the module objects imported at the top of each file and do not re-import inside test bodies.
- No new dependency (`pyfakefs` is rejected); no patch of `pathlib.Path` methods.
- `tests/gui_viewers/test_merge_tab.py` is out of scope until the Tk replacement decision is carried out.

## Implementation Strategy

- Implementation scope: route the `parse_qfx` reads through `open_for_read`; add and use the three `qdx_probe` helpers; rework the `tmp_path` tests of the six in-scope test files; remove the unused `tmp_path` parameter of `test_iter_utf16le_strings_extracts_readable_runs`, the `_mk_qif` helper, and the redundant in-function import in `tests/controllers/test_qif_loader_protocol.py`.
- New classes/functions/commands: `qdx_probe.ensure_dir`, `qdx_probe.write_bytes`, `qdx_probe.write_text`; test-local fakes and stub path classes kept inside the test file that uses them (there is no `conftest.py` under `tests/`).
- Dependency changes: none.
- Logging/telemetry additions: none.
- Rollout plan: none required; behavior is unchanged.
- Seeded test condition "parity of written output between the path-based and stream-based entry points": not applicable, because the design adds no second entry point.

## Acceptance Criteria

- [x] AC-1: A search of the in-scope test files for `tmp_path`, `tmpdir`, and `tempfile` returns no match. Verify: `git grep -nE "tmp_path|tmpdir|tempfile" -- tests/controllers/test_qif_loader_protocol.py tests/legacy/test_qdx_probe.py tests/legacy/test_qfx_to_txn.py tests/legacy/test_qif_to_csv_unit.py tests/legacy/test_qif_writer.py tests/legacy/test_qif_writer_extra.py` prints nothing and exits 1; output recorded under `evidence/qa/`.
- [x] AC-2: No test reworked or added by this feature creates, opens, reads, writes, or deletes a real file or directory, whether through `open`, `Path.open`, `Path.write_text`, `Path.read_text`, `Path.write_bytes`, `Path.read_bytes`, `Path.mkdir`, `Path.touch`, or `Path.unlink`. Verify: `git grep -nE "open\(|write_text|read_text|write_bytes|read_bytes|mkdir|touch\(|unlink" --` over the in-scope test files, with each hit in a reworked or added test classified in `evidence/qa/` as a call on a stub path object, a call to a recording fake, or a call made while `builtins.open` or the module boundary helper is replaced through `monkeypatch`. The unchanged `memfs` tests are covered by the Non-Goals.
- [x] AC-3: The collected test count of each in-scope test file is not lower than its count at the Phase 0 baseline of this feature. Verify: `env -u VIRTUAL_ENV poetry run pytest --collect-only -q <file>` for each in-scope test file, compared with the Phase 0 collection record under `evidence/baseline/`.
- [x] AC-4: Each reworked test keeps assertions equivalent to its original assertions, with no assertion removed or weakened. In particular: existence checks become recorder-key checks on the expected path; read-back text checks become checks on the captured text; the `Café` test asserts the captured encoding is `"utf-8"` and that the captured text re-encoded with it decodes to text containing `PCafé\n`; the empty-input writer test asserts the opener was called once and the captured text is `""`; the `load_transactions_with_stats` test keeps `lines_read > 0` or tightens it. Verify: reviewer inspection of the per-test old-assertion to new-assertion table in the plan against the branch diff.
- [x] AC-5: The reworked `run_probe` tests cover each of these input combinations: `out=None` with a QIF stub path whose `exists()` returns `True`; `out` a `.txt` path with a QIF stub path whose `exists()` returns `True`; `out` a directory path with `qif=None`. The `.txt` test asserts that `ensure_dir` received `out.parent`, that every returned artifact path was written through `write_bytes`, that one artifact name contains `00000004`, and that the report text written through `write_text` equals the returned report; the directory test asserts that `ensure_dir` received the directory and that `<dir>/qdx_probe_report.txt` was written with non-empty text. Verify: inspection of `tests/legacy/test_qdx_probe.py` and AC-12 for `qdx_probe.py` branch coverage.
- [x] AC-6: The writer tests preserve newline and CRLF behavior: the QIF capturing fake constructs `io.StringIO(newline=<received newline>)`, records `encoding` and `ensure_parent`, and captures text in `close()`; the CRLF and LF assertions of the CSV writer tests in `tests/legacy/test_qif_writer_extra.py` are unchanged and pass. Verify: inspection of `tests/legacy/test_qif_writer.py` and `tests/legacy/test_qif_writer_extra.py`, and a launcher run of both files that exits 0.
- [x] AC-7: The public signatures of all existing functions in `quicken_helper/legacy/qfx_to_txns.py` and `quicken_helper/legacy/qdx_probe.py` are unchanged, `parse_qfx` routes both reads through `open_for_read` with an explicit `binary` argument and keeps the text read outside the `try`, and every existing caller works without modification. Verify: inspection of `def` lines in `git diff main...HEAD -- quicken_helper/`; `git diff --name-only main...HEAD` lists no caller module; Pyright reports 0 errors (AC-10).
- [x] AC-8: Under `quicken_helper/`, the branch diff changes only `quicken_helper/legacy/qfx_to_txns.py` and `quicken_helper/legacy/qdx_probe.py`; `quicken_helper/controllers/qif_loader.py` and `quicken_helper/legacy/qif_writer.py` are unchanged; `pyproject.toml` and `poetry.lock` are unchanged. Verify: `git diff --name-only main...HEAD -- quicken_helper/ pyproject.toml poetry.lock`.
- [x] AC-9: Each new production helper has its own unit tests in `tests/legacy/test_qdx_probe.py` that call it with a recording stub path: `ensure_dir` (valid: `mkdir` called with `parents=True, exist_ok=True`; error: an `OSError` raised by the stub propagates), `write_bytes` (valid data; empty `b""`; error: `OSError` propagates), `write_text` (valid text written with `encoding="utf-8"`; empty `""`; error: `OSError` propagates). `parse_qfx` through the new seam has tests in `tests/legacy/test_qfx_to_txn.py` for empty text (returns `[]`), malformed input (an unterminated `<STMTTRN>` block returns `[]`; a non-numeric `TRNAMT` yields amount `0.0`), and a `FileNotFoundError` raised by the patched `open_for_read` propagating, with the fallback path made deterministic by a fake `ofxparse` entry in `sys.modules` through `monkeypatch.setitem`. Each new helper has a Google-style docstring. Verify: inspection and a launcher run of both test files that exits 0.
- [x] AC-10: Black, Ruff, and Pyright strict report no errors, and the branch diff adds no `# noqa` or `# type: ignore`. Verify: `env -u VIRTUAL_ENV poetry run black --check .`, `env -u VIRTUAL_ENV poetry run ruff check --no-fix`, `env -u VIRTUAL_ENV poetry run pyright` (0 errors); `git diff main...HEAD -U0 | grep -E "^\+.*(# noqa|# type: ignore)"` prints nothing.
- [x] AC-11: The pytest launcher suite passes in the final QA loop. Verify: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing` exits 0 (with `logs/` present at the repository root); output recorded under `evidence/qa/`.
- [x] AC-12: Total line and branch coverage stay at or above the `CLAUDE.md` thresholds (64% line, 44% branch); neither total line coverage nor total branch coverage is lower than the Phase 0 baseline of this feature; and no line or branch coverage figure of any file under `quicken_helper/` (including `qdx_probe.py`, `qfx_to_txns.py`, `qif_loader.py`, and `qif_writer.py`) is lower than its Phase 0 baseline figure. Verify: `artifacts/python/coverage.json` from the AC-11 run compared with the Phase 0 baseline, with the per-file comparison recorded under `evidence/coverage/`.
- [x] AC-13: `tests/gui_viewers/test_merge_tab.py` is unchanged. Verify: `git diff --name-only main...HEAD -- tests/gui_viewers/test_merge_tab.py` prints nothing.
- [x] AC-14: No path listed as a key in `.push-down-manifest.json` is changed. Verify: the intersection of `git diff --name-only main...HEAD` with the manifest keys is empty; result recorded under `evidence/qa/`.
- [x] AC-15: Every touched production and test file is at or below 800 logical lines. Verify: logical line count of each file in `git diff --name-only main...HEAD -- quicken_helper/ tests/`.
- [x] AC-16: CI on the pull-request head is green: `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate` conclude `success` for the head SHA. Verify: `gh pr checks <pr-number>` and the S9 CI green gate record. This criterion is CI-dependent and is checked off at S9 per the `acceptance-criteria-tracking` skill.

## Non-Goals

- `tests/gui_viewers/test_merge_tab.py` (deferred until the Tk replacement).
- The Linux behavior of the existing `memfs` tests, in which `Path("MEM://...").parent.mkdir` creates a `MEM:` directory in the working directory instead of raising as on Windows (research `## Risks`). The `memfs` tests are not changed by this feature; the behavior is a follow-up candidate.
- Any increase of the coverage thresholds (tracked in `.dev/potential/2026-12-02-coverage-threshold-increase.md`).
- The import-time logging defect (the logging configuration opens `logs/app.log` at import time) and the ConvertTab empty-input path guard defect.
- Merging the two reads of `parse_qfx` into one.

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests or demos
- [ ] Behavior matches acceptance criteria in all documented environments
- [ ] Tests updated/added (unit/integration as applicable)
- [ ] Edge cases and error handling covered by tests
- [ ] Docs updated (README, .dev/active/... links)
- [ ] Telemetry/logging added or updated (if applicable)
- [ ] Toolchain pass completed (format → lint → type-check → test)

## Seeded Test Conditions (from potential)

- [ ] Unit coverage of each new in-memory seam (valid input, empty input, malformed input). Mapped to AC-9.
- [ ] Parity of written output between the path-based and stream-based entry points. Not applicable: the selected design adds no stream-based entry point (see Implementation Strategy).
- [ ] Full launcher run under `-n auto` with no failures. Mapped to AC-11.
