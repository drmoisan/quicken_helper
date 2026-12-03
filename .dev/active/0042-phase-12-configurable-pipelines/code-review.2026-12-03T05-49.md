# Code Review: Phase 12.3 Typed Pipeline and Default Conversion Pipeline (#42)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0042-phase-12-configurable-pipelines`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 42.
**Base Branch:** `origin/main` (merge base `5d3556497d5d8f0f99818ed6a211a2f968269ecc`)
**Head Branch:** `feature/phase-12-configurable-pipelines-42` (reviewed head `7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9`, pull request #43)
**Review Type:** First review

---

## Executive Summary

The branch adds a generic typed pipeline (`quicken_helper/controllers/pipeline.py`) and the default conversion pipeline over it (`quicken_helper/controllers/conversion_pipeline.py`), with unit, property, and differential tests, additive members in the headless Tk test helper, and the development dependency `hypothesis`. Evidence reviewed: the full diff from `5d35564` to `7094e27`; both new modules in full; all six new test files in full and the diff of `tests/gui_viewers/headless_tk.py`; `ConvertTab.run_conversion`, `_load_qif_transactions_with_stats`, and `_txn_to_dict` in `quicken_helper/gui_viewers/convert_tab.py` (unchanged, read for equivalence); the imports of `quicken_helper/gui_viewers/helpers.py` and `quicken_helper/gui_viewers/__init__.py`; the `pyproject.toml`, `poetry.lock`, and `.gitignore` diffs; the baseline, final-QC, per-file coverage, parity-discrimination, headless-helper control, deviation, authorization, follow-up, PR-body, and CI records; `artifacts/python/coverage.json` of the final run; `artifacts/pr_context.summary.txt` (generated 2026-12-03 05:43 UTC at the reviewed head); and CI run 47044802103 (job list, head SHA, run log).

**What changed:**
- `pipeline.py` (new, 496 lines): `PipelineStep[C]` (frozen; empty name rejected), `PipelineConfigurationError(ValueError)` with `step_name` and four subclasses, `PipelineStepError(Exception)` with `step_name`, `step_registry`, `Pipeline[C]` (rules 2 to 4 at construction; `run` with progress, cancellation, and step-error wrapping), `build_pipeline` (rule 1, then `Pipeline`).
- `conversion_pipeline.py` (new, 395 lines): `ConversionRequest` (frozen; four option sets validated in `__post_init__`), `ConversionContext` (frozen), `load_conversion_transactions`, `write_conversion_output`, `filter_date_range_step`, `filter_payees_step`, `conversion_step_registry`, `default_conversion_pipeline`, `run_conversion_pipeline`.
- `headless_tk.py`: `VarStub.traces` and `trace_add`, `WidgetStub.master`, `destroy`, `update_idletasks`, `TextStub.see`, and `Radiobutton` and `Combobox` in the ttk stub names.
- `pyproject.toml`, `poetry.lock`: `hypothesis` 6.170.27 (dev group) and its dependency `sortedcontainers` 2.4.0; `.gitignore`: `/.hypothesis/`.

**Top 3 risks:**
1. The conversion sequence now exists in two places (`ConvertTab.run_conversion` and the default pipeline). This is specified and guarded by the parity test with negative controls, but a future change to one copy fails the parity test until the other copy follows (Info, accepted by design).
2. `PipelineStep.role` is constrained only by its `Literal` type. A role value outside the three names (possible once a configuration loader exists) would be accepted and treated as a transform by the rule checks (Info).
3. Several records (CI evidence, PR-body record, AC-30 and AC-31 check-offs, two user-story check-offs) are uncommitted at the reviewed head (Info).

**PR readiness recommendation:** **Ready** — no blocking finding; CI is green at the reviewed head. The items below are records housekeeping and optional improvements.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `quicken_helper/controllers/conversion_pipeline.py` | `ConversionRequest.__post_init__` lines 122-128; nested `load` lines 322-328 and `write` lines 330-335 | `.claude/rules/self-explanatory-code-commenting.md` requires each function docstring to state parameters and returns. `__post_init__` has no `Returns:` section; the nested `load` and `write` step functions have one-line docstrings without `Args:` or `Returns:`. The `ConversionRequest` class docstring has no explicit purpose or usage section, although its content covers them. AC-22 ("every class and function has a docstring") is met. | Add `Args:` and `Returns:` sections to the two nested step functions and `Returns: None.` to `__post_init__` in a later change. | Docstring completeness under the commenting rule. | Code read |
| Info | `quicken_helper/controllers/pipeline.py` | `PipelineStep`, lines 81-95; `_check_role_positions`, lines 281-292 | `role` is not validated at run time. A step with a role outside `{"source", "transform", "sink"}` passes `__post_init__` and is treated as a transform by rules 3 and 4. All current callers pass literals, and the spec does not require run-time validation; values from a future configuration loader could reach it untyped. | Optional: reject an unknown role in `PipelineStep.__post_init__`, as `ConversionRequest` does for its option fields. | Consistent fail-fast behavior for untyped input. | Code read; spec `### Pipeline construction` |
| Info | pull request #43 body; `.dev/active/0042-phase-12-configurable-pipelines/evidence/other/pr-body.2026-12-03T05-46.md` | `### Tests` | The body says the property tests are "configured with `derandomize=True` and `database=None`". Every `@given` test also sets `deadline=None` (nine of nine). | Add `deadline=None` to the sentence. | Accuracy of the merge record. | `gh pr view 43 --json body`; reviewer read of both property modules |
| Info | `tests/controllers/test_pipeline.py`, `tests/controllers/test_pipeline_properties.py`, `tests/controllers/test_conversion_pipeline_run.py` | `RecordingReporter` at lines 36, 57, 66 | The recording reporter is defined three times in this branch (and five times in the #40 tests). The copy in `test_pipeline_properties.py` keeps the `cancel` and `fail` hooks, which no test in that module uses. | Optional: move one configurable recorder into a shared test helper module under `tests/`, or drop the unused hooks from the property-module copy. | Reusability principle in `general-code-change.md`; reduces drift between copies. | File read; Grep of `tests/` |
| Info | `quicken_helper/controllers/pipeline.py`, `tests/controllers/test_pipeline.py`, `tests/controllers/test_conversion_pipeline_run.py` | whole files | Logical line counts are 496, 499, and 499; each is below the 500-line guidance tier that AC-29 uses as its bound, with one to four lines of margin. A later addition to any of them reaches the guidance tier. | Plan a split (for example, the rule checks of `pipeline.py` into a private module) before the next addition. | File-size guidance tier; AC-29 bound. | Reviewer logical line count |
| Info | `quicken_helper/controllers/conversion_pipeline.py`; `quicken_helper/gui_viewers/convert_tab.py` | module docstring; `run_conversion` | The conversion sequence is duplicated between `ConvertTab.run_conversion` and the default pipeline, and `conversion_pipeline.py` imports `quicken_helper.gui_viewers.helpers`. Both are specified (spec `## Overview`, decision D2), stated in the module docstrings and the PR body, and recorded as follow-ups 1 and 5. `helpers.py` imports no toolkit and the `gui_viewers` package exposes `App` lazily, so the import loads no Tk module. | None for this change; complete follow-ups 1 and 5 with the GUI replacement. | Accepted design constraint. | Code read; `evidence/other/follow-ups.2026-12-03T05-39.md` |
| Info | `.dev/active/0042-phase-12-configurable-pipelines/` | working tree | `evidence/qa-gates/ci-run.2026-12-03T05-46.md` and `evidence/other/pr-body.2026-12-03T05-46.md` are untracked; AC-30 and AC-31 in `spec.md` and the last two items in `user-story.md` are checked only in the working tree. | Commit the records with these review artifacts and confirm CI on the resulting head. | CI-dependent check-off protocol. | `git status --short`; `git diff -- spec.md user-story.md` |

No Blocker, Major, or Warning finding. No covered file in the branch diff is at or above 700 logical lines (largest: `tests/controllers/test_pipeline.py` and `tests/controllers/test_conversion_pipeline_run.py` 499, `quicken_helper/controllers/pipeline.py` 496).

---

## Implementation Audit

### Python implementation audit (if applicable)

#### What changed well

- Construction errors and precedence. `Pipeline.__init__` rejects an empty name, copies the steps into a tuple, and applies `_check_unique_names`, `_check_required_roles`, `_check_role_positions` in table order; `build_pipeline` applies rule 1 over `step_names` in input order before any resolution. Rule 3 iterates `("source", "sink")`, so `"source"` is named when both are missing and `step_name` is `None`. Rule 4 scans in list order and reports the first source at an index other than 0 or sink at an index other than the last; because only one step can sit at index 0 and one at the last index, this also enforces "exactly one" of each. Each message contains the `repr` of the offending name or role. Every error derives from `PipelineConfigurationError(ValueError)`.
- Step order and exactly-once execution. `run` iterates `self._steps` once, threading the context through `_run_step`; no step is retried or skipped. The exhaustive selection test (16 cases), the composition property, and the call-log equality with `step_names` confirm this.
- Error wrapping. `_run_step` places only `step.run(...)` inside the `try`; `except OperationCancelledError: raise` precedes `except Exception as error: raise PipelineStepError(..., step_name=step.name) from error`, so cancellation passes unwrapped, `__cause__` is the original object, and `BaseException` subclasses propagate unwrapped. The cancellation check and the reporter calls are outside the `try`, so their exceptions are not wrapped.
- Progress pairing. `progress.start(len(steps), label=name)` precedes the `try`; `finish()` is in the `finally`. Every exit after `start` returns (success, step error, cancellation at a check or from a step, `advance` error) passes through `finish` once; a raising `start` leaves `finish` uncalled; a raising `finish` on the success path propagates once. No reporter call follows `finish`.
- Token checks. `check_cancelled(cancellation)` runs before each step, including the first; no check follows the last step, so a completed sink is never followed by a cancellation (tested by `test_run_cancel_after_last_step_completes`). The token is forwarded to each step by identity; the reporter is not forwarded.
- Request validation. `ConversionRequest.__post_init__` checks the four option fields in declaration order against frozensets equal to the spec's allowed sets, and the message contains the field name and the `repr` of the value.
- Purity and I/O location. `filter_date_range_step` and `filter_payees_step` pass `list(context.transactions)` (a new list over the same record objects) to the `helpers` functions and return `dataclasses.replace(context, transactions=tuple(result))`; they do not mutate the context or records (unit and property tests compare against a deep copy). The `load` step calls only the injected loader and the `write` step only the injected writer. The default loader and writer reach files only through `qfx_to_txns.parse_qfx`, `qif_loader.load_transactions_with_stats`, `io_service.write_qif` / `write_csv`, and `qif_writer.write_csv_exploded` / `write_csv_flat`.
- Equivalence with `ConvertTab`. The reviewer compared both copies line by line: suffix selection (`.qfx`, `.ofx`, case-insensitive), QFX statistics (`lines_read=0`, `transactions_skipped=0`), QIF load with `encoding` (default `"utf-8"` in both) and the `to_dict` branch of `_txn_to_dict`, filter calls (the unconditional pipeline calls return `list(txns)` for empty options, as the spec states and the property test confirms), and the writer dispatch order (QIF first, then `quicken-windows`, `quicken-mac`, then exploded or flat). The pipeline does not reproduce the `DataSession` cache branch or the unreachable `parse_qif_unified_protocol` fallback, as specified.
- Import-time behavior. Module-level statements of both modules are imports, type aliases, frozensets, tuple and string constants, and definitions. No pipeline, token, executor, thread, logger configuration, or I/O is created at import. `tests/test_import_side_effects.py` passes in the final run and CI.

#### Typing and API notes

- New public API: `quicken_helper.controllers.pipeline` (twelve names) and `quicken_helper.controllers.conversion_pipeline` (request, context, type aliases, constants, and seven functions). The allowed-value frozensets (`OUTPUT_FORMATS`, `CSV_PROFILES`, `PAYEE_MATCH_MODES`, `PAYEE_COMBINE_MODES`) are public module constants not listed in the spec's API surface; they are additive.
- PEP 695 syntax throughout; Pyright strict accepts the generic functions and the nested step closures.
- `TxnDict = dict[str, Any]` is the one `Any`, commented, and identical to the alias in `convert_tab.py`.

#### Error handling and logging

- No log statement added. Parse warnings are kept in `ConversionContext.stats` and do not stop the run, matching `ConvertTab`.
- The only broad handler is the step boundary in `_run_step`, which re-raises with context and chaining.

#### Dependency and repository hygiene

- `pyproject.toml` adds one development dependency line; `poetry.lock` adds exactly the `hypothesis` and `sortedcontainers` package blocks (both `groups = ["dev"]`) and changes only the `content-hash` line. No existing locked version changes. `poetry check --lock` passes locally and the CI static job passes.
- `.gitignore` adds one root-anchored line `/.hypothesis/`; `git status --porcelain` lists no `.hypothesis` path at review time.

---

## Test Quality Audit

The tests assert complete reporter event sequences (`start` total and label, one `advance(1)` per step, a single trailing `finish`), exception identity (`is`) for step, reporter, and cancellation errors, `__cause__` identity, token identity per step, `step_name` values and the `repr` in messages for each of 21 rule cases, record identity for filter results, and deep-copy equality of the input context. Exhaustive tests cover every source and sink placement among two transforms (24 permutations) and every ordered selection of three transforms (16).

Property tests: nine `@given` tests, each decorated with `@settings(derandomize=True, database=None, deadline=None)`; none configures a database, a storage directory, or a profile. Each docstring begins with `Property:` and states what is asserted. The properties are substantive: the composition test compares the result with a left fold and the call log with `step_names`; the construction test compares every outcome with an oracle written from the rule table and asserts that no step function runs; the request test asserts success exactly when all four values are documented and otherwise the first undocumented field and the value `repr`; the filter tests assert equality with the `helpers` result, record identity, unchanged input, identity for empty options, and order independence of the two filters. The construction oracle follows the same rule table as the implementation, so it confirms consistency with the table rather than an independent derivation; the exhaustive placement test and the 21 explicit rule cases supply independent checks.

Differential parity test: the fixture imports `convert_tab` through `import_with_headless_tk`, constructs the real `ConvertTab` with stub widgets, sets its Tk variables and payee text from the matrix case, and calls `tab.run_conversion()`; the pipeline side builds the mapped `ConversionRequest` and calls `run_conversion_pipeline`. Both read the same inline QIF or QFX text through the patched `open_for_read` functions and write into one in-memory store; the test asserts no error message box, the final "Done" message, non-empty Tk text, text equality, and, for filtered cases, that the filters remove some records and keep some. Four negative controls (omitted payee filter, omitted date filter, flat writer for the exploded route, loader that drops a record) each assert that the texts differ, which shows the comparison detects those divergences. All eleven matrix cases from the spec are present with the spec's IDs.

Determinism: no test starts a thread, sleeps, reads a clock, or creates a temporary file (reviewer added-line scan). Cancellation is triggered by reporter hooks or by an in-memory stream's `read`. `TaskRunner` runs over `InlineExecutor`.

Test helper: the `headless_tk.py` diff adds members and replaces only the `ttk_names` tuple line and three docstring lines; the three dependent modules passed 58 tests before and after the edit.

### Reviewed test and QA artifacts

- `tests/controllers/test_pipeline.py` (499 lines), `tests/controllers/test_pipeline_properties.py` (281), `tests/controllers/test_conversion_pipeline.py` (305), `tests/controllers/test_conversion_pipeline_run.py` (499), `tests/controllers/test_conversion_pipeline_properties.py` (202), `tests/gui_viewers/test_convert_tab_pipeline_parity.py` (313), and the diff of `tests/gui_viewers/headless_tk.py` (327).
- `evidence/regression-testing/parity-discrimination.2026-12-03T05-34.md`; `evidence/qa-gates/parity-node-ids.2026-12-03T05-34.md`, `headless-helper-control.2026-12-03T05-31.md`, `final-qc-python-static.2026-12-03T05-36.md`, `final-qc-pytest.2026-12-03T05-37.md`, `coverage-per-file.2026-12-03T05-38.md`, `scope-check.2026-12-03T05-38.md`, `ci-run.2026-12-03T05-46.md`; `evidence/other/deviation-conversion-tests.2026-12-03T05-28.md`, `owner-authorization-hypothesis.2026-12-03T04-29.md`, `follow-ups.2026-12-03T05-39.md`, `pr-body.2026-12-03T05-46.md`.

### Quality assessment prompts

- **Determinism:** derandomized property generation, no example database, no deadline; no threads, clocks, or file access.
- **Isolation:** function-scoped `monkeypatch`; each test builds its own objects; the shared `PLAIN` registry holds frozen, non-recording steps.
- **Speed:** 1177 tests in 22.94 s in CI.
- **Diagnostics:** event-list and text equality assertions print both sides on failure.
- **Location:** all test files are in the mirrored `tests/` tree; none is colocated with production code.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | No credentials or tokens in the diff. |
| No unsafe subprocess or command construction | ✅ PASS | No subprocess use added. |
| Input validation at boundaries | ✅ PASS | `ConversionRequest` rejects values outside each option set; pipeline construction rejects invalid step lists; empty names rejected. Step roles are typed only (Info finding). |
| Error handling remains explicit | ✅ PASS | One broad handler at the step boundary, re-raised as `PipelineStepError` with chaining; cancellation passes through. |
| Configuration / path handling is safe | ✅ PASS | `pyproject.toml` and `poetry.lock` change only by the authorized development dependency; `.gitignore` adds one ignore line; no coverage `omit` or `exclude`; added-line scan finds no `noqa`, `type: ignore`, `pyright: ignore`, or `pragma`. |
| CI workflow change | N/A | `.github/` unchanged. |
| Documentation accuracy and tone | ✅ PASS | Docstrings match the traced behavior; records are factual and neutral. The PR body omits `deadline=None` from the property-test settings sentence (Info finding). |

---

## Research Log

No external research was required. The reviewer read both new modules in full, traced every exit path of `Pipeline.run` and `_run_step`, compared the conversion module with `ConvertTab.run_conversion`, `_load_qif_transactions_with_stats`, and `_txn_to_dict`, confirmed that `gui_viewers/__init__.py` and `helpers.py` import no toolkit, read all new test files and the helper diff, filtered the `poetry.lock` diff to its non-hash lines, cross-read the totals, per-file summaries, and `missing_lines` of `artifacts/python/coverage.json`, re-counted logical lines of every changed Python file, scanned the added lines for suppression, timing, thread, temporary-file, and Hypothesis storage tokens, ran `git check-ignore` and `git status --porcelain` for the Hypothesis cache, and confirmed the PR head, CI jobs, CI log lines, the PR body, and the repository default branch with `gh`.

---

## Verdict

Construction raises the error of the first failing rule in table order with the specified `step_name` and message content; `run` executes each step exactly once in order, checks the token before each step, wraps ordinary step failures in `PipelineStepError` with `__cause__` identity while passing cancellation and reporter errors through, and calls `finish` exactly once for every `start` that returns; the filter steps are pure and I/O occurs only in the injected loader and writer; the parity test runs the real `ConvertTab.run_conversion` and the pipeline on the same in-memory input and its negative controls show it detects divergence; the property tests state real properties under `derandomize=True`, `database=None`, and `deadline=None`; and no suppression, pragma, or coverage exclusion is added. Both new production files are at 100% line and branch coverage, the lock diff adds only `hypothesis` and `sortedcontainers`, and CI is green at `7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9`. No blocking finding.
