# Code Review: ConvertTab Empty Input Path Guard (#28)

---

**Review Date:** 2026-12-02
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0028-convert-tab-empty-input-path-guard`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 28.
**Base Branch:** `origin/main` (commit `e2b979ca65c787944906a30f08277e2b0c49babe`)
**Head Branch:** `bug/convert-tab-empty-input-path-guard-28` (commit `e5a41972c973a2b04616f03909ea146c6311e2da`, pull request #29)
**Review Type:** Initial review

---

## Executive Summary

The branch fixes a guard defect in `ConvertTab.run_conversion`. `Path("")` is the current directory, which is truthy and exists, so the old guards never fired for an empty field. The new code validates the raw strings before any `Path` is built, through a pure function `validate_conversion_paths` and a thin seam `_is_existing_file`. The code diff covers two files (about 60 added production lines, about 170 test lines). Evidence reviewed: the diff from `e2b979c` to `e5a4197`, the plan and `issue.md`, the baseline and final QA artifacts, the CI run 46931953011 results, and the changed test and production files.

**What changed:**
`quicken_helper/gui_viewers/convert_tab.py` gains `_is_existing_file` (lines 40-55) and `validate_conversion_paths` (lines 58-83); `run_conversion` (line 362) reads the raw strings, calls the validation with `is_file=_is_existing_file`, shows `self.mb.showerror("Error", message)` and returns on a message, then builds the `Path` objects. `tests/gui_viewers/test_convert_tab.py` strengthens `test_run_missing_input_shows_error` and `test_run_missing_output_shows_error` (parametrized over empty and whitespace-only text; exact message, no writer, no loader, no `log.exception`, no `ERROR:` in the tab log) and adds three tests for the new functions.

Behavior equivalence for valid inputs: the old code built both `Path` objects from the stripped strings and proceeded after the guards; the new code builds the same objects from the same stripped strings after a validation that returns `None` for any input that exists and is not a directory and for any non-blank output. The overwrite prompt, conversion, and later steps are unchanged. Intended differences: a blank or whitespace-only input or output is rejected, and a directory input is rejected.

**Top 3 risks:**
1. The tests run on Windows in CI only; no Linux run exists. Inspection finds no Windows-specific assertion, but the Linux outcome is unexecuted.
2. The unchanged valid-path `run_conversion` tests reach the real `Path.is_dir` on a fake path (read-only `stat`, returns False on every platform).
3. The test file is 730 lines, above the 700-line advisory tier.

**PR readiness recommendation:** **Go** — no blocking finding; behavior, tests, coverage, and CI evidence agree.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Warning | `tests/gui_viewers/test_convert_tab.py` | whole file (730 lines) | The file is at or above the 700-line advisory tier (730 physical lines; the logical count equals 730 because the file ends with a line terminator that adds no line). | Look for a logical split when the file is next changed, for example the `validate_conversion_paths` and `_is_existing_file` tests into their own module. | Advisory tier of the file-size policy; no gate fails below 801 lines. | `wc -l` count of the file at the reviewed head |
| Info | `quicken_helper/gui_viewers/convert_tab.py` | 362-376 | The `ConvertTab.run_conversion start` log line (line 374-376) now runs after the guard, so a rejected request no longer logs a start line. | None required; optionally log the rejection at `debug` or `info` level. | Diagnostic difference only; no user-visible or contractual behavior. | Diff of `run_conversion` |
| Info | `tests/gui_viewers/test_convert_tab.py` | `test_run_decline_overwrite_does_not_write`, `test_run_writes_csv_windows_profile` (unchanged) | With `Path.exists` patched True, `_is_existing_file` calls the real `Path.is_dir` on a fake path. This is a read-only `stat` of a nonexistent path and returns False on Windows and POSIX. | Optionally patch `Path.is_dir` in `_patch_path_exists` the next time that helper changes. | Strict reading of "no real filesystem access"; outcome is deterministic and no file is created. | Plan section "Chosen seam"; inspection |
| Info | `.dev/active/0028-convert-tab-empty-input-path-guard/evidence/qa-gates/scope-check.2026-12-02T16-58.md` | Output Summary | The scope check derived the merge base from `origin/master` because no `origin/main` ref exists locally. | None; the reviewer confirmed the code diff against `e2b979c`. | Recorded for traceability. | Scope-check artifact; `git diff --name-only e2b979c..e5a4197` |

No Blockers, Majors, or Minors.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- The validation is a pure function with an injected `is_file` predicate, so the guard logic is tested without disk access, and the filesystem call lives in a one-line seam.
- The empty-text check runs before `is_file`, which avoids the `Path("")` current-directory trap; a test (`test_validate_conversion_paths_skips_is_file_for_empty_input`) proves `is_file` is not consulted.
- `run_conversion` keeps its `try` block and the later behavior; only the guard and the point of `Path` construction move.
- The strengthened tests assert the guard path, not the handler: they check the exact error list, that the loader recorder (which raises if called) and writer recorder were not called, that `log.exception` was not called, and that the tab log holds no `ERROR:` text. The fail-before record shows 17 failures before the fix, including the four `run_conversion` cases that reached the loader.

#### Typing and API notes

- Both functions are fully annotated (`str | None`, `Callable[[Path], bool]`, keyword-only `is_file`); Pyright strict reports 0 errors.
- `validate_conversion_paths` is a new public module-level function; no existing signature changed.
- No new suppression: the filter for added lines containing `noqa`, `type: ignore`, or `pyright:` returns no match; the `# type: ignore[misc]` lines in the diff are context.

#### Error handling and logging

- The validation runs inside the existing `try`, so an unexpected error from `is_dir` reaches the same handler as an error from `Path.exists` did before.
- Docstrings follow the commenting rule: purpose, `Args`, `Returns`, side effects; `_is_existing_file` states that it is a thin seam and why. The decision comment on input-before-output and empty-before-`is_file` ordering is present; the `if message is not None` branch is a trivial guard clause. No numbered notes.

---

## Test Quality Audit

The evidence supports the changed behavior at the unit level, with CI executing the suite on Windows.

### Reviewed test and QA artifacts

- `tests/gui_viewers/test_convert_tab.py` — new and strengthened tests (lines 489-730); parametrized, with assertion messages and Arrange-Act-Assert markers.
- `evidence/regression-testing/fail-before.2026-12-02T16-58.md` — 17 failures before the fix; the failures are the intended ones.
- `evidence/qa-gates/pytest-coverage-final.2026-12-02T16-58.md`, `coverage-comparison.2026-12-02T16-58.md` — 444 passed; `convert_tab.py` covered lines 171 -> 180 and branches 26 -> 30; missed lines unchanged at 59, missed branches 30 -> 28.
- `evidence/qa-gates/ci-run.2026-12-02T17-10.md` — CI at the reviewed head: five checks pass; 444 passed; line 64.41%, branch 44.44%.

### Quality assessment prompts

- **Determinism:** No clock, randomness, network, or temporary file; fakes and recorders are installed by `monkeypatch`.
- **Isolation:** One behavior per test; the pure function, the seam, and the dialog path each have their own tests.
- **Speed:** 444 tests in 7.22 s in CI.
- **Diagnostics:** Assertions carry messages; list equality prints the recorded dialogs.
- **Platform independence (inspection):** No assertion depends on drive letters or backslash semantics. `C:\fake\...` strings are opaque text for the patched predicate and relative nonexistent names on POSIX. `Path(name).name` in the `_is_existing_file` test is identical on both. The Linux result is not executed; no Linux test run exists.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | Diff inspection; no credential or token. |
| No unsafe subprocess or command construction | N/A | No subprocess in the diff. |
| Input validation at boundaries | ✅ PASS | The user-supplied path text is validated before any `Path` is built; blank, whitespace-only, missing, and directory input are rejected. |
| Error handling remains explicit | ✅ PASS | The broad handler is unchanged; the guard path returns through `showerror` with a specific message. |
| Configuration / path handling is safe | ✅ PASS | Input is stripped once for validation and stripped again for `Path` construction with the same result; no resolution against a real directory in tests. |

---

## Research Log

No external research was required.

---

## Verdict

The change is ready for normal pull-request flow. The guard defect is fixed at its cause, valid-input behavior is equivalent, the strengthened tests demonstrably reach the guard and not the exception handler, and coverage and CI evidence are consistent. There is no blocking finding. The 730-line test file is a non-blocking Warning, and the Linux outcome of the tests rests on inspection because no Linux test run exists.
