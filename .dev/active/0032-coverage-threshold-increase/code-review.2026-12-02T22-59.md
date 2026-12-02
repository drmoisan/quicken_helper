# Code Review: Coverage Threshold Increase (#32)

---

**Review Date:** 2026-12-02
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0032-coverage-threshold-increase`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 32.
**Base Branch:** `origin/main` (merge base `8d65ec9a726fd1412f2da543b26620bb68c017be`)
**Head Branch:** `feature/coverage-threshold-increase-32` (reviewed head `eacf2eb234d89e0f057749507d26c2401cb60278`, pull request #33)
**Review Type:** First review

---

## Executive Summary

The branch is test-only plus a threshold edit. It adds 22 test files and extends 6 under `tests/` (140 test functions; 270 additional collected test cases, 562 to 832), raises the `CLAUDE.md` `## Coverage Thresholds` figures from 64% line and 44% branch to 85% and 75%, and adds the feature records. No production file, workflow, `pyproject.toml`, or `poetry.lock` changes. Evidence reviewed: the full diff from `8d65ec9` to `eacf2eb`, the `Phase 0 baseline` and final-QA artifacts, the coverage comparison, the threshold-edit and self-review artifacts, the defect follow-up record, `artifacts/python/coverage.json` of the final run, CI run 46989189868 (API, check rollup, and run log), and reviewer scans of the added test lines (suppression tokens, temporary-file and process tokens, private access, docstrings, loop comments, assertion presence, basenames, logical line counts).

**What changed:**
- `tests/data_model/**`: ordering, equality, and emit tests for the `q_wrapper` value objects; `ExcelTransaction` and `ExcelSplit`; `ClearedStatus`; parser edge cases on in-memory text.
- `tests/utilities/**`: parametrized boundary matrices for `convert_value` and the scalar and collection converters; `data_conversion` and `excel_io` through replaced readers.
- `tests/controllers/**`: `match_excel` workflows with replaced `read_excel_df` and loader; `match_session` scoring paths with a scripted `compare_txn`; `io_service` writer dispatch and errors; extensions of four existing files.
- `tests/legacy/**`: `qdx_probe` with replaced `read_bytes`; `qif_writer` with a module-level `open` recorder and `ensure_parent=False`; `qfx_to_txns` extensions.
- `tests/gui_viewers/**`: pure-logic helpers, `tk_protocols`, CSV profiles through a fake path object, the lazy `App` accessor through a stub module in `sys.modules`, and `category_popout` extensions.
- `CLAUDE.md`: threshold lines now `- Line coverage >= 85%` and `- Branch coverage >= 75%`; the interim labels and the stale potential-entry link are removed.

**Top 3 risks:**
1. Several tests characterize current behavior of code with known defects by testing around them (F1 to F6). When a defect is fixed, the corresponding tests may need new cases for the corrected path; none asserts the defective result, so a fix should not break them.
2. `test_qif_value_object_ordering.py` asserts that `QAccount.to_dict` raises `NotImplementedError` (production message "not implemented yet"). This pins a placeholder; the test will fail, by design, when the method is implemented.
3. Four unchanged GUI modules remain below the new per-file thresholds (`scaling.py`, `utils.py`, `convert_tab.py`, `app.py` branch). Any later change that modifies them must first raise them to 85% / 75%.

**PR readiness recommendation:** **Ready** — no blocking finding; CI is green at the reviewed head. One non-blocking housekeeping item remains (commit the uncommitted CI evidence and check-offs with the review records).

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Info | `tests/data_model/q_wrapper/test_qif_value_object_ordering.py` | `QAccount.to_dict` test | Asserts `NotImplementedError` with `match="not implemented"` for `QAccount.to_dict`, whose production message is `QAccount.to_dict is not implemented yet`. This is the documented current behavior (spec F2 states the method raises by design) and is not in the defect list, but it characterizes a placeholder. | None required now; when `QAccount.to_dict` is implemented (for example in the F2 follow-up), replace the test with assertions on the returned mapping. | Avoids a surprise failure being read as a regression. | Diff of the file; `quicken_helper/data_model/q_wrapper/q_account.py` line 66 |
| Info | `tests/legacy/test_qif_writer_legacy_write.py` | `opener` fixture | `open` is installed on the `qif_writer` module with `monkeypatch.setattr(..., raising=False)`, which shadows the builtin for that module only. The fixture restores it at teardown, and each test passes `ensure_parent=False`, so no directory or file is created. | None required. A later production change could inject an opener seam on `write_qif`, which would remove the module-level shadowing. | Patch technique is valid under `.claude/rules/python.md` (patch at the import location used by the unit). | Reviewer read of lines 1-120 |
| Info | `tests/controllers/test_category_match_session.py` | added test of `apply_to_excel` | `pd.DataFrame.to_excel` is replaced at class level (`raising=False`) for the test's duration. Restoration is through `monkeypatch`, and xdist workers are separate processes. | None required. | Patch scope is wider than the unit, though safe. | Diff line `monkeypatch.setattr(pd.DataFrame, "to_excel", fake_to_excel, raising=False)` |
| Info | `tests/controllers/test_category_match_session.py`, `test_match_helpers.py`, `test_qif_loader_protocol.py`, `tests/gui_viewers/test_category_popout.py`, `tests/legacy/test_qfx_to_txn.py` | pre-existing lines | A reviewer AST scan finds functions and stub classes without docstrings in these extended files; every one is on a pre-existing line outside the added hunks. The added lines all carry docstrings. | Optional follow-up to add docstrings when these files are next edited. | `.claude/rules/self-explanatory-code-commenting.md`; not introduced by this branch. | `git diff -U0 8d65ec9..eacf2eb` hunk ranges compared with the scan line numbers |
| Info | `.dev/active/0032-coverage-threshold-increase/evidence/qa-gates/ci-run.2026-12-02T22-54.md`, `spec.md`, `user-story.md` | working tree | The CI evidence for the reviewed head and the AC-15 and US-6 check-offs are uncommitted. | Commit them with these review records and confirm CI on the resulting head. | Traceability; CI-dependent check-off protocol. | `git status` at review start; `git show HEAD:<file>` counts 14 checked spec criteria and 5 checked user-story criteria |
| Info | `.claude/agent-memory/**` | working tree | Agent memory files restating the former 64% / 44% thresholds are stale after the raise (listed in the defect follow-up record). These files are not in the branch diff. | Owning agents update them. | Prevents agents applying the superseded thresholds. | `evidence/other/defect-followups.2026-12-02T22-44.md` `## Agent memory files that restate 64% and 44%` |

No Blocker, Major, Minor, or Warning finding. No covered file in the branch diff is at or above 700 logical lines (largest: `tests/legacy/test_qfx_to_txn.py` 441).

---

## Implementation Audit

### Python implementation audit (if applicable)

#### What changed well

- Coverage was raised by exercising behavior through public functions and module-level seams only: the reviewer found no access to a `_`-prefixed production attribute and no new `# type: ignore`, `# noqa`, `# pyright:`, or `# pragma: no cover` comment in the added lines.
- Every module-global replacement uses `monkeypatch`, so the suite stays order-independent under `pytest -n auto`.
- Known defects are handled as the spec requires: the tests avoid the defective paths (explicit splits for F1, default account for F2, no `!Type:Invst` security codes for F3, stub emitters following the documented `emit_qif(out)` contract for F4, one distinct value for F5, mapping sources for F6, stub `app` module for F11), and each defect is recorded for follow-up.
- `CLAUDE.md` edit matches the spec replacement text with one recorded wording change, and the CI step parsed it (`threshold 85% from CLAUDE.md`, `threshold 75% from CLAUDE.md` in the run log).

#### Typing and API notes

- No public API change. Test code is fully annotated and Pyright strict clean; `cast` passes duck-typed stubs through typed parameters.

#### Error handling and logging

- No production change. Tests assert specific exception types with message fragments (`TypeError` naming the type, `AttributeError` naming the attribute, `NotImplementedError` for unsupported export).

---

## Test Quality Audit

The new tests assert returned values, written text, raised exception types and messages, and recorded stub calls. A reviewer AST scan found no added test function without an assertion or `pytest.raises`, so no test only executes lines.

### Reviewed test and QA artifacts

- `tests/data_model/q_wrapper/test_qif_file_emit_fallbacks.py` (426 lines) and the three ordering files — emit fallback paths and rich-comparison results on real value objects.
- `tests/controllers/test_match_excel_workflows.py` (323 lines) — `FrameReader` and loader recorders at the `match_excel` import location; `emit_qif_transactions` dispatch asserted on exact written text.
- `tests/legacy/test_qif_writer_legacy_write.py` (242 lines) — `OpenRecorder` and `KeptOpenStringIO`; record normalization for dict, `to_dict`, and dataclass inputs.
- `tests/gui_viewers/test_gui_viewers_package.py` (45 lines) — lazy `App` accessor through a stub module; unknown attribute raises `AttributeError`.
- `tests/gui_viewers/test_helpers.py` (362 lines) — filter and formatting helpers on in-memory rows.
- `evidence/qa-gates/final-qc-python-static.2026-12-02T22-40.md`, `final-qc-pytest.2026-12-02T22-40.md` — clean restart pass; 832 passed; 91.89% / 87.67%.
- `evidence/qa-gates/coverage-comparison.2026-12-02T22-41.md` — 79 files compared, 0 FAIL; line counts, basenames, token searches.
- `evidence/qa-gates/threshold-edit.2026-12-02T22-42.md` — edit made after the final-QA evidence; confirming static pass.
- `evidence/qa-gates/ci-run.2026-12-02T22-54.md` — five checks pass at the reviewed head; re-verified by the reviewer with `gh`.

### Quality assessment prompts

- **Determinism:** in-memory inputs; no clock, randomness, network, process, or file I/O; set-order and local-time assertions avoided.
- **Isolation:** every patch through `monkeypatch`; function-scoped fixtures; `sys.modules` change through `monkeypatch.setitem`.
- **Speed:** 832 tests in 8.64 s in CI.
- **Diagnostics:** exact-value and exact-list comparisons; `pytest.raises(..., match=...)`.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | No credentials or tokens in the diff. |
| No unsafe subprocess or command construction | ✅ PASS | No production change; no `subprocess` or `os.system` in the added test lines. |
| Input validation at boundaries | N/A | No production change. |
| Error handling remains explicit | ✅ PASS | No handler added; tests assert specific exceptions. |
| Configuration / path handling is safe | ✅ PASS | `pyproject.toml` unchanged; no coverage `omit` or `exclude`; no file-size baseline change. |
| CI workflow change | N/A | `.github/workflows/ci.yml` unchanged; the CI step reads the new figures from `CLAUDE.md`. |
| Documentation accuracy and tone | ✅ PASS | `CLAUDE.md` section and feature records are factual and neutral; the new section text names the supporting evidence folder. |

---

## Research Log

No external research was required. The reviewer cross-read the totals and per-file figures of `artifacts/python/coverage.json` (4021/4376 lines, 1187/1354 branches), confirmed the PR head, check rollup, and coverage step log lines with `gh`, re-counted logical lines of every changed test file at the base and head, checked basename uniqueness under `tests/`, intersected the changed paths with `.push-down-manifest.json`, and ran an AST scan of the 28 changed test files for docstrings, loop intent comments, and assertion presence.

---

## Verdict

The branch meets its objective without production change or coverage exclusion: repository coverage is 91.89% line and 87.67% branch, the raised thresholds are in `CLAUDE.md`, and CI enforces them green at `eacf2eb234d89e0f057749507d26c2401cb60278`. The tests are isolated, deterministic, free of temporary files and suppressions, placed in the mirrored package directories, and below 500 lines each. No blocking finding; the remaining items are informational.
