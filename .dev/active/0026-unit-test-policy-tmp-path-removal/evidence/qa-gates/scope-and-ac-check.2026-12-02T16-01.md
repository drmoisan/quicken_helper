# Scope and Acceptance Check (issue #26)

Timestamp: 2026-12-02T16-01
Command: sh SCRATCH/issue-26-scope-check.sh (BASE = `git merge-base origin/main HEAD`; uses SCRATCH/issue-26-check-manifest.py and SCRATCH/issue-26-ac-checks.py --all)
EXIT_CODE: 0
Output Summary: Every [P4-T3] acceptance condition holds on the working tree (no commit exists yet; the orchestrator re-runs this task on the committed head). AC-1 grep exits 1 (no match); every AC-2 hit in a reworked or added test is classified below; the `quicken_helper` diff and porcelain list exactly `quicken_helper/legacy/qdx_probe.py` and `quicken_helper/legacy/qfx_to_txns.py` with no `pyproject.toml` or `poetry.lock` entry; the suppression filter prints nothing (grep exit 1); the `test_merge_tab.py` diff prints nothing and porcelain shows no `??` line under `tests`; the manifest intersection is `none`; every changed file is at most 800 logical lines; `issue-26-ac-checks.py --all` prints `159 PASS, 0 FAIL`.

## Results by Criterion

| Criterion | Command | Exit | Result |
|---|---|---|---|
| AC-1 | `git grep -nE "tmp_path\|tmpdir\|tempfile" -- <six files>` | 1 | no match |
| AC-2 | `git grep -nE "open\(\|write_text\|read_text\|write_bytes\|read_bytes\|mkdir\|touch\(\|unlink" -- <six files>` | 0 | 63 hits, classified below |
| AC-7, AC-8 | `git diff --name-only BASE -- quicken_helper pyproject.toml poetry.lock` | 0 | `quicken_helper/legacy/qdx_probe.py`, `quicken_helper/legacy/qfx_to_txns.py` |
| AC-7, AC-8 | `git status --porcelain -- quicken_helper pyproject.toml poetry.lock` | 0 | ` M` for the same two files only |
| AC-10 | `git diff BASE -U0 -- quicken_helper tests` filtered for added `# noqa` or `# type: ignore` | 1 | nothing printed |
| AC-13 | `git diff --name-only BASE -- tests/gui_viewers/test_merge_tab.py` | 0 | nothing printed |
| AC-13 | `git status --porcelain -- tests` | 0 | six ` M` lines (the in-scope files); no `??` line |
| AC-14 | `issue-26-check-manifest.py BASE` | 0 | 706 manifest keys, 52 changed paths, `INTERSECTION: none` |
| AC-15 | logical line count per changed file | n/a | all at most 800 (table below) |
| C0 to C9 | `issue-26-ac-checks.py --all` | 0 | `159 PASS, 0 FAIL` |

## AC-2 Classification (hits in reworked or added tests and their helpers)

- `tests/legacy/test_qdx_probe.py` lines 20 to 114 (`_StubPath`, `_ProbeIoRecorder`): definitions and docstrings of the stub path object and the recording fake; no real file call.
- `tests/legacy/test_qdx_probe.py` `test_read_bytes_reads_exact_file_bytes` and the eight `ensure_dir`/`write_bytes`/`write_text` tests: calls on a stub path object (`cast("Path", stub)`).
- `tests/legacy/test_qdx_probe.py` the three `run_probe` tests: `monkeypatch.setattr(qdx, "write_bytes"|"write_text", recorder...)` replacements and a comment; calls to a recording fake while the module boundary helpers are replaced through `monkeypatch`.
- `tests/legacy/test_qif_to_csv_unit.py` `test__open_for_write_uses_builtins_open` (lines 70 to 121): `mkdir` on the stub parent (stub path object); `fake_open` is called while `builtins.open` is replaced through `monkeypatch`.
- `tests/legacy/test_qif_writer.py` line 41 and `tests/legacy/test_qif_writer_extra.py` line 107 (`fake_open` in `_capture_qif`): recording fake installed over `qw._open_for_write` through `monkeypatch`.
- Not reworked by this feature and unchanged from BASE: `tests/legacy/test_qif_to_csv_unit.py` lines 33 and 56 (`memfs` fixture, Non-Goal), `tests/legacy/test_qif_writer.py` line 263 (`_capture_csv`), `tests/legacy/test_qif_writer_extra.py` lines 29 and 56 (`_capture_csv_and_args`, `_capture_csv_text`).
- `tests/legacy/test_qfx_to_txn.py` and `tests/controllers/test_qif_loader_protocol.py`: no hit (their fakes are named `*_open_for_read`, which the pattern does not match); both patch the module boundary `open_for_read` through `monkeypatch`.

## AC-15 Logical Line Counts

| File | Lines |
|---|---|
| `quicken_helper/legacy/qdx_probe.py` | 371 |
| `quicken_helper/legacy/qfx_to_txns.py` | 146 |
| `tests/controllers/test_qif_loader_protocol.py` | 244 |
| `tests/legacy/test_qdx_probe.py` | 368 |
| `tests/legacy/test_qfx_to_txn.py` | 323 |
| `tests/legacy/test_qif_to_csv_unit.py` | 412 |
| `tests/legacy/test_qif_writer.py` | 443 |
| `tests/legacy/test_qif_writer_extra.py` | 299 |
