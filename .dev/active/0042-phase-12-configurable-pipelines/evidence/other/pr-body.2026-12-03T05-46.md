## Suggested title

feat(controllers): add typed pipeline and default conversion pipeline

## Summary

- Adds `quicken_helper/controllers/pipeline.py`: a validated, typed pipeline of named steps with progress reporting, cancellation, and step-level error wrapping (`PipelineStepError` names the failing step).
- Adds `quicken_helper/controllers/conversion_pipeline.py`: a typed `ConversionRequest`, a default loader and writer, built-in filter steps, and `run_conversion_pipeline`, which expresses the QIF-to-CSV and QIF-to-QIF conversion as the default pipeline (`load`, `filter_date_range`, `filter_payees`, `write`).
- Invalid pipeline configurations (unknown step, repeated step, missing source or sink, misplaced source or sink) fail at construction with a specific error type that carries `step_name`.
- The default pipeline writes text equal to the real `ConvertTab.run_conversion` for each of the eleven cases of the parity matrix.
- The Tk interface is unchanged and does not call the pipeline. No file under `quicken_helper/gui_viewers/` is modified.
- The pipeline has no production caller until the sidecar exists; tests are its only callers.
- Adds the development dependency `hypothesis` (see Backward Compatibility).

## Why

The QIF-to-CSV and QIF-to-QIF conversion flow exists only inside the Tk method `ConvertTab.run_conversion`. Its loaders, filters, and writers are toolkit-independent, but the sequence, the load-branch selection, the dictionary conversion, and the writer dispatch are embedded in Tk code. The planned Python sidecar of the replacement GUI has no conversion entry point, and the flow cannot be tested or reported on step by step. Phase 12.3 of the remediation roadmap, "Configurable pipelines", had not been started. This change builds on the progress and cancellation contract delivered by #40.

## What Changed

### Core feature

- `quicken_helper/controllers/pipeline.py` (new): `PipelineStep`, `Pipeline`, `build_pipeline`, `step_registry`, `StepRole`, `StepFunction`, and the error types `PipelineConfigurationError` (a `ValueError`), `UnknownStepError`, `DuplicateStepError`, `MissingRequiredStepError`, `StepOrderError`, and `PipelineStepError`. The module imports only the standard library and `quicken_helper.utilities.progress`.
- `quicken_helper/controllers/conversion_pipeline.py` (new): `ConversionRequest`, `load_conversion_transactions`, `write_conversion_output`, `filter_date_range_step`, `filter_payees_step`, `conversion_step_registry`, `default_conversion_pipeline`, and `run_conversion_pipeline`.

### Tests

- `tests/controllers/test_pipeline.py`, `tests/controllers/test_conversion_pipeline.py`, and `tests/controllers/test_conversion_pipeline_run.py`: unit tests, including exhaustive source and sink placement and exhaustive step ordering, cancellation, error wrapping, and `TaskRunner` outcomes.
- `tests/controllers/test_pipeline_properties.py` and `tests/controllers/test_conversion_pipeline_properties.py`: property-based tests (composition, construction validation, registry, request validation, pure filter steps), configured with `derandomize=True` and `database=None`.
- `tests/gui_viewers/test_convert_tab_pipeline_parity.py`: differential test of the pipeline against the real `ConvertTab.run_conversion`, run headlessly, over eleven matrix cases and four negative controls.
- `tests/gui_viewers/headless_tk.py`: additive members only. `VarStub.traces` and `VarStub.trace_add`; `WidgetStub.master`, `WidgetStub.destroy`, and `WidgetStub.update_idletasks`; `TextStub.see`; and `Radiobutton` and `Combobox` added to `ttk_names`. No member is removed. `test_merge_tab_actions.py`, `test_merge_tab_previews.py`, and `test_probe_tab.py` pass unchanged (58 passed before the edit and after it).

### Tooling and dependencies

- `pyproject.toml` and `poetry.lock`: `hypothesis` is added to the development group (`^6.170.27`, locked at 6.170.27). The lock file also gains `sortedcontainers` 2.4.0 as the transitive dependency of `hypothesis`. No existing locked version changed.
- `.gitignore`: one added line, `/.hypothesis/`, for the Hypothesis tool cache.

### Docs

- Feature folder `.dev/active/0042-phase-12-configurable-pipelines/` (issue, user story, spec, plan, research, evidence), and the promotion record moved under `.dev/potential/promoted/`.

## Architecture / How It Fits Together

- `Pipeline.run(context, *, progress, cancellation)` reports `start(<step count>, label=<pipeline name>)`, one `advance(1)` per step, and `finish()` on every exit path entered after `start` returns. Cancellation is checked before each step; `OperationCancelledError` propagates unwrapped. Any other `Exception` raised by a step is wrapped in `PipelineStepError` with the original exception as `__cause__`. Reporter errors are not wrapped.
- `run_conversion_pipeline` builds a context from the `ConversionRequest`, runs the default pipeline (or a supplied one), and returns the final context with the filtered records and the loaded `ParseStats`. The loader and writer are injectable.
- Steps other than the source and sink perform no I/O; I/O occurs only in the injected loader and writer. A request from the sidecar can be submitted through `TaskRunner` as `lambda progress, token: run_conversion_pipeline(request, progress=progress, cancellation=token)`.
- `conversion_pipeline.py` imports `quicken_helper.gui_viewers.helpers`, which has no toolkit import (precedent: `io_service.py` importing `gui_viewers.csv_profiles`).

## Verification

### Completed

Local results recorded in the feature evidence (paths relative to `.dev/active/0042-phase-12-configurable-pipelines/`):

- Full pytest suite: 1177 passed, 0 failed (Phase 0 baseline: 1014 passed). Evidence: `evidence/qa-gates/final-qc-pytest.2026-12-03T05-37.md`.
- Coverage: 95.36% line (4422/4637) and 92.85% branch (1285/1384), against thresholds of 85% and 75%. Both new production files are at 100% line and 100% branch (`pipeline.py` 95/95 lines and 26/26 branches; `conversion_pipeline.py` 94/94 lines and 16/16 branches). No existing file or repository total lost coverage. Evidence: `evidence/qa-gates/coverage-per-file.2026-12-03T05-38.md`.
- Black, Ruff (`--no-fix`), and Pyright (strict) clean in one pass; `poetry check --lock` exits 0. Evidence: `evidence/qa-gates/final-qc-python-static.2026-12-03T05-36.md`.
- Equivalence: each of the eleven comparison cases of the parity matrix passed; the text written by `run_conversion_pipeline` equals the text written by the real `ConvertTab.run_conversion`, and is non-empty. Four negative controls (omitted payee filter, omitted date filter, wrong writer route, altered loader) each produce different output, which records that the comparison discriminates. 15 tests passed. Evidence: `evidence/qa-gates/parity-node-ids.2026-12-03T05-34.md` and `evidence/regression-testing/parity-discrimination.2026-12-03T05-34.md`.
- Scope check: no change under `quicken_helper/` other than the two new files, no change to `.github/`, `CLAUDE.md`, or `config/file-size-baseline.json`, no suppression token or coverage exclusion added, and every new or modified file is below 500 lines. Evidence: `evidence/qa-gates/scope-check.2026-12-03T05-38.md`.
- CI: workflow `CI` runs on the pull request head. Its result is recorded after the run and is not claimed here.

### Recommended

```text
env -u VIRTUAL_ENV poetry run black --check .
env -u VIRTUAL_ENV poetry run ruff check --no-fix
env -u VIRTUAL_ENV poetry run pyright
env -u VIRTUAL_ENV poetry check --lock
sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing
```

## Backward Compatibility / Migration Notes

- The Tk interface is unchanged. No file under `quicken_helper/gui_viewers/` is modified, and the Tk interface does not call the pipeline.
- No existing production file changes. No runtime dependency changes.
- New development dependency: `hypothesis` (owner-authorized), with `sortedcontainers` as its transitive dependency in `poetry.lock`; no existing locked version changed. `.gitignore` gains the line `/.hypothesis/`. CI installs the development group, so the package is available to Pyright and pytest.
- Not delivered: a declarative or versioned configuration format, and a merge-flow pipeline.

## Risks and Mitigations

- Duplication: the conversion sequence is duplicated in `ConvertTab.run_conversion` until the Tk interface is retired, because no file under `quicken_helper/gui_viewers/` may change. The differential parity test detects divergence between the two copies, and the module docstrings state the duplication.
- No production caller: the pipeline is used only by tests until the sidecar exists, so production behavior is unaffected. Rollback is a revert of this pull request.
- Layering: `conversion_pipeline.py` depends on `gui_viewers.helpers`. The follow-up below relocates toolkit-independent modules before the Tk interface is removed.
- Test helper edit: the `headless_tk.py` additions are additive; the three dependent test modules pass unchanged.

## Review Guide

1. `quicken_helper/controllers/pipeline.py`: construction rules, then `Pipeline.run`.
2. `quicken_helper/controllers/conversion_pipeline.py`: request validation, loader, writer dispatch, steps, default pipeline.
3. `tests/gui_viewers/test_convert_tab_pipeline_parity.py` and the additions to `tests/gui_viewers/headless_tk.py`.
4. Unit and property tests under `tests/controllers/`.
5. `pyproject.toml`, `poetry.lock` (127 inserted lines, 1 changed `content-hash` line), and `.gitignore`.
6. The feature folder under `.dev/active/0042-phase-12-configurable-pipelines/` is documentation and evidence and needs no line-by-line review.

## Follow-ups

- Sidecar wiring: point the replacement GUI conversion request at `run_conversion_pipeline` through `TaskRunner`, and retire the Tk copy of the sequence when the Tk interface is retired.
- Nested progress: map the per-transaction progress of the `load` step into the pipeline-level reporter without a second `start`.
- `DataSession` reuse: add an optional loader that consults a `DataSession` cache; this branch is excluded from the equivalence guarantee.
- Versioned configuration loader on top of `build_pipeline`, once the React UI defines saved pipelines.
- Relocate toolkit-independent modules (the filters in `helpers.py` and `csv_profiles.py`) out of `quicken_helper/gui_viewers/` before the Tk interface is removed.
- Write-and-replace output, so that a cancellation or failure during `write` leaves no partial file (shared with the #40 export-hooks follow-up).
- Merge-flow pipeline, which requires the copy design recorded as the #40 follow-up for `apply_excel_splits`.

## GitHub Auto-close

- Closes #42

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_011KVLXFZHdC4zGsTfypjJFh

