# Code Review: Import-Time Logging Configuration (#30)

---

**Review Date:** 2026-12-02
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0030-import-time-logging-configuration`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 30.
**Base Branch:** `origin/main` (merge base `a3bd9106aa15af2e13f7a96fa24a401450eac58a`)
**Head Branch:** `feature/import-time-logging-configuration-30` (reviewed head `c68ee240035af5d58d168852fe8fbed56356943a`, pull request #31)
**Review Type:** Re-review after remediation cycle 1 (first review `code-review.2026-12-02T19-12.md` at head `bef706071c74ed6098bab79f2bc30c268c2ede6a`)

---

## Executive Summary

The production change (logging configured once from `main()` instead of at import in six modules) is unchanged since the first review; `git diff --name-status bef7060 c68ee24` lists no path under `quicken_helper/`. Remediation cycle 1 added seven test files and edited `tests/utilities/test_config_logging.py` (commit `d5f9629`), and commit `c68ee24` added `config/file-size-baseline.json`. Evidence reviewed: the full diff from `a3bd910` to `c68ee24`, the cycle-1 diff from `bef7060` to `c68ee24`, the remediation gate, coverage comparison, and self-review artifacts, the owner decision record, CI run 46971525901 (`gh pr checks 31`), and the per-file figures of `artifacts/python/coverage.json`.

**What changed since the first review:**
- `tests/controllers/test_data_session.py`: recorders replace the QIF loader, the `mex` namespace, and the group mapper on the `data_session` module; tests cover path coercion, encoding forwarding, cache reuse and replacement, and error propagation.
- `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_sections.py` and `..._transactions.py`: the real parser runs on in-memory line lists; parametrized header classification and entry-parser matrices.
- `tests/gui_viewers/headless_tk.py`: shared typed stubs for `tkinter`, `ttk`, `filedialog`, and `messagebox`, and `import_with_headless_tk`, which re-imports a tab module against the stubs with every change registered on `monkeypatch`.
- `tests/gui_viewers/test_merge_tab_actions.py`, `test_merge_tab_previews.py`, `test_probe_tab.py`: drive the tab handlers headlessly and assert widget contents, recorded collaborator calls, and message-box calls.
- `tests/utilities/test_config_logging.py`: both first-review notes resolved (`object` in `_Recorder.calls`; justification comments on `dict[str, Any]`; the `vars(...)` lookup replaced by a test through the public `configure_logging`).
- `config/file-size-baseline.json`: two entries, `merge_tab.py` 993 and `tests/gui_viewers/test_merge_tab.py` 1201, both equal to the current logical line counts.

**Top 3 risks:**
1. `merge_tab.py` remains at 993 lines; the baseline permits it to stay that size. The split is deferred (spec `## Out of Scope`).
2. Several GUI tests replace `Path.exists` (and in the probe tests `Path.read_bytes`) at class level for the duration of the test. The replacement is restored by `monkeypatch` and is process-local under pytest-xdist, but any other code that calls `Path.exists` during the test sees the stub.
3. The GUI tests call `_`-prefixed tab handlers through an `Any`-typed tab, which ties them to handler names; a rename of a handler fails the tests rather than silently passing.

**PR readiness recommendation:** **Ready** — all first-review blocking findings are resolved and CI is green at the reviewed head. One non-blocking housekeeping item remains (commit the CI evidence file with the review records).

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Warning | `quicken_helper/gui_viewers/merge_tab.py` | whole file | 993 logical lines, at or above the 700-line advisory tier; covered by a `config/file-size-baseline.json` entry of 993. | Split along tab sections in a follow-up when scheduled; tighten the baseline entry when the file shrinks. | Advisory tier of the file-size policy. | `git show c68ee24:quicken_helper/gui_viewers/merge_tab.py` (993 logical lines) |
| Info | `config/file-size-baseline.json` | `files` | New baseline file with two entries, added on the recorded owner decision for first-review finding 5. Both sizes equal the current logical line counts, and a scan of all covered files at the head finds no other file above 800 lines. The schema matches the harness reference (`schemaVersion` 1, `hardLimit` 800). | None required. | Owner-authorized exception; recorded in the policy audit `### Approved Exceptions`. | `evidence/other/owner-decision-file-size-baseline.2026-12-02T21-10.md`; reviewer line-count scan |
| Info | `tests/gui_viewers/test_merge_tab_actions.py`, `tests/gui_viewers/test_probe_tab.py` | `_patch_exists`, `_patch_path_io` | `Path.exists` and `Path.read_bytes` are replaced on the `Path` class for the test's duration. Restoration is through `monkeypatch`, and each xdist worker is a separate process, so there is no cross-test leakage. | Optionally inject a path-check seam on the tab in a later production change, which would remove the class-level patch. | Patch scope is wider than the unit under test, though safe. | Reviewer read of both helpers |
| Info | `tests/gui_viewers/headless_tk.py` | module import | Test modules import the helper as `from headless_tk import ...`, which depends on pytest's rootdir-based `sys.path` insertion for `tests/gui_viewers/` (the directory has no `__init__.py`). A second top-level test helper named `headless_tk` elsewhere under `tests/` would collide. | None required; keep the helper name unique. | Import-path robustness. | `tests/gui_viewers/` listing; Pyright and CI pass |
| Info | `tests/gui_viewers/test_merge_tab_actions.py`, `test_merge_tab_previews.py`, `test_probe_tab.py` | `_make_tab` and helpers | `Any` is used for the tab object, each use with a justification comment; private handlers (`_m_load`, `_p_run_probe`) are driven directly. Pyright does not report private usage on `Any`. | None required; the tab class is defined in a module executed against stub `tkinter`, so its static type is not available. | `.claude/rules/python.md`: `Any` only when unavoidable and commented. | Diff of the three test files |
| Info | `.dev/active/0030-import-time-logging-configuration/evidence/qa-gates/ci-run.2026-12-02T21-12.md` | working tree | The CI evidence for the reviewed head is uncommitted. | Commit it with these review records. | Traceability. | `git status` at review start |

No Blocker, Major, or Minor finding. All five first-review Blocker findings are resolved:

| First-review finding | Status | Evidence |
|---|---|---|
| 1 `data_session.py` coverage | Resolved: 100.00% / 100.00% (52/52, 4/4) | `remediation-gate.2026-12-02T19-50.md`; reviewer cross-read of `coverage.json` |
| 2 `qif_file_parser_emitter.py` coverage | Resolved: 94.42% / 85.71% (254/269, 96/112) | same |
| 3 `merge_tab.py` coverage | Resolved: 88.98% / 80.51% (436/490, 95/118) | same |
| 4 `probe_tab.py` coverage | Resolved: 100.00% / 100.00% (130/130, 22/22) | same |
| 5 `merge_tab.py` above 800 lines without baseline | Resolved by owner-authorized baseline entry at 993 | `config/file-size-baseline.json`; owner decision record |

---

## Implementation Audit

### Python implementation audit (if applicable)

#### What changed well

- Production code is unchanged since the first review, so the earlier implementation assessment stands: pure resolution and dictionary construction, the directory created before configuration, retryable failure, `LOGGING` not mutated, and `main()` with keyword-only seams.
- The remediation is test-only and adds no `omit` or `exclude` entry; coverage was raised by exercising behavior.

#### Typing and API notes

- No public API change in cycle 1.
- Test-side `Any` is limited and commented; `cast` passes sentinel objects through typed parameters; no `# noqa`, `# type: ignore`, or `# pyright:` comment is added.

#### Error handling and logging

- Unchanged in production. The new tests assert the user-visible handling of loader, probe, `startfile`, and `read_bytes` errors through the recorded message-box calls.

---

## Test Quality Audit

The new tests assert behavior: widget contents (`tab.p_report.content`, `tab.p_artifacts.items`, the Info text), exact recorded collaborator calls with arguments, exact message-box tuples, and resulting session state. They do not assert private implementation details beyond calling the handlers the GUI binds.

### Reviewed test and QA artifacts

- `tests/controllers/test_data_session.py` — 9 tests; recorders installed at the `data_session` import location; path coercion, encoding, cache, and error paths. No file is opened.
- `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_sections.py` — 10 test functions; section classification matrix (bank, category, tag, memorized, security, unknown, AutoSwitch handling); entry-parser matrix; a failing `from_dict` case patched on the parser module.
- `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py` — 10 tests; transaction and split parsing and emission to strings.
- `tests/gui_viewers/headless_tk.py` — 295 lines; typed stubs; `import_with_headless_tk` imports the real module first, installs the stubs with `monkeypatch.setitem`, removes the cached module with `monkeypatch.delitem`, and registers the parent-package attribute for restoration, so the real modules are restored at teardown.
- `tests/gui_viewers/test_merge_tab_actions.py` (13 tests), `test_merge_tab_previews.py` (9 tests) — `MatchSession`, `mex`, `write_qif`, the popout, and `Path.exists` replaced; load, match, unmatch, save, overwrite prompt, and previews asserted.
- `tests/gui_viewers/test_probe_tab.py` — 14 tests; `qdx_probe`, `os`, `sys`, `subprocess`, and `decode_best_effort` replaced on the module; platform dispatch parametrized (`win32` -> `startfile`, macOS -> `Popen(["open", ...])`, Linux -> `Popen(["xdg-open", ...])`) with recorders, so no process starts.
- `tests/utilities/test_config_logging.py` — 12 test functions; first-review notes resolved.
- `evidence/qa-gates/remediation-gate.2026-12-02T19-50.md` — Black, Ruff, Pyright clean; 562 passed; per-file targets PASS.
- `evidence/qa-gates/coverage-comparison.2026-12-02T19-50.md` — 79 files compared, 0 FAIL; logical line counts of the new files; suppression and temporary-file search with no match.
- `evidence/qa-gates/ci-run.2026-12-02T19-55.md` (head `d5f9629`) and `evidence/qa-gates/ci-run.2026-12-02T21-12.md` (reviewed head) — five checks pass; 562 passed; 77.77% / 58.49%.

### Quality assessment prompts

- **Determinism:** in-memory inputs; platform patched on the module; no clock, randomness, network, process, or file I/O.
- **Isolation:** every patch through `monkeypatch`; function-scoped fixtures; `sys.modules` changes restored; process-per-worker under `-n auto`.
- **Speed:** 562 tests in 10.14 s in CI.
- **Diagnostics:** exact-list and exact-tuple comparisons give pytest diffs; messages on key assertions.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | No credentials or tokens in the diff. |
| No unsafe subprocess or command construction | ✅ PASS | No production subprocess call added; the tests replace `subprocess.Popen` and `os.startfile` with recorders. |
| Input validation at boundaries | ✅ PASS | Unchanged from the first review (blank `QUICKEN_HELPER_LOG_DIR` treated as unset). |
| Error handling remains explicit | ✅ PASS | Seam errors propagate unchanged; no broad handler added. |
| Configuration / path handling is safe | ✅ PASS | `config/file-size-baseline.json` is data only; its entries equal the current sizes and permit no growth. |
| CI workflow change | ✅ PASS | Unchanged since the first review; `Workflow lint` passes at the reviewed head. |
| Documentation accuracy and tone | ✅ PASS | Unchanged since the first review; the owner decision record and evidence files are factual and neutral. |

---

## Research Log

No external research was required. The reviewer verified the baseline schema against the harness reference file, re-counted logical lines of every covered file at the head, cross-read the per-file coverage figures from `artifacts/python/coverage.json` (written by the remediation gate run), and confirmed the PR head and CI results with `gh`.

---

## Verdict

The remediation resolves all five first-review blocking findings. The four modified legacy modules now exceed the modified-file coverage thresholds through behavior tests that use no temporary files, real filesystem writes, real processes, or a display, and that are isolated under pytest-xdist. The file-size finding is closed by an owner-authorized baseline whose entries equal the current sizes. CI is green at `c68ee240035af5d58d168852fe8fbed56356943a`. The remaining items are non-blocking: the `merge_tab.py` advisory-tier Warning and committing the CI evidence file.
