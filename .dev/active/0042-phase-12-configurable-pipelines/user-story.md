# `phase-12-configurable-pipelines` — User Story

- Issue: #42
- Owner: repository owner
- Status: Ready for planning
- Last Updated: 2026-12-03
- Work Mode: full-feature
- Spec: `.dev/active/0042-phase-12-configurable-pipelines/spec.md`

## Story Statement

- As the developer of the future Python sidecar of the replacement GUI, I want a toolkit-independent conversion entry point that takes a typed request, reports step-level progress, honors cancellation, and names the failing step, so that a conversion request from the new interface can be submitted through `TaskRunner` without calling Tk code.
- As the maintainer of the conversion flow, I want the conversion expressed as a validated pipeline of named steps that is proven output-identical to `ConvertTab.run_conversion`, so that the flow can be tested step by step and the Tk copy can be retired later without a change in output.

## Problem / Why

The QIF-to-CSV and QIF-to-QIF conversion flow exists only inside the Tk method `ConvertTab.run_conversion`. Its loaders, filters, and writers are toolkit-independent, but the sequence, the load-branch selection, the dictionary conversion, and the writer dispatch are embedded in Tk code. The planned sidecar has no conversion entry point, and the flow cannot be tested or reported on step by step. The remediation roadmap item Phase 12.3, "Configurable pipelines", has not been started.

## Personas & Scenarios

- Persona: sidecar developer
  - Builds the Python process that serves the replacement GUI and translates JSON requests into controller calls.
  - Cares about typed inputs that reject invalid values early, a single callable per operation, progress that can be shown to the user, cooperative cancellation, and error results that identify what failed.
  - Constraint: may not depend on `tkinter` or on any file under `quicken_helper/gui_viewers/` that imports it.
- Persona: conversion-flow maintainer
  - Maintains the conversion behavior while the Tk interface is still in use.
  - Cares that the extracted flow produces the same output as the Tk flow and that each step is testable in isolation without files.
  - Constraint: no file under `quicken_helper/gui_viewers/` may change in this issue, so the Tk copy of the sequence remains until the Tk interface is retired.
- Scenario: sidecar conversion request
  - The sidecar receives a request to convert a QIF file to a Quicken Windows CSV with a payee filter.
  - It builds a `ConversionRequest`; a misspelled profile value is rejected with a `ValueError` naming the field.
  - It submits `run_conversion_pipeline(request, progress=..., cancellation=token)` through `TaskRunner`.
  - The reporter shows each step (`load`, `filter_date_range`, `filter_payees`, `write`). If the user cancels, the outcome is `cancelled` and no write follows the check. If a step fails, the outcome is `failed` with a `PipelineStepError` naming the step.
- Scenario: maintainer verifies equivalence
  - The maintainer changes a filter or writer function.
  - The differential test runs the real `ConvertTab.run_conversion` headlessly and the default pipeline on the same in-memory input for each writer route, with and without filters, and for a QFX input, and fails on any difference in output text.

## Acceptance Criteria

### Sidecar developer

- [x] A typed `ConversionRequest` rejects option values outside the allowed sets at construction (spec AC-12).
- [x] `run_conversion_pipeline` returns the final context with filtered records and parse statistics, and accepts injected loader, writer, and pipeline (spec AC-16, AC-17).
- [x] A pipeline run reports one progress unit per step and calls `finish` exactly once for every `start` on each exit path (spec AC-7, AC-8, AC-9, AC-10).
- [x] Cancellation before any step or during the QIF load raises `OperationCancelledError` unwrapped and prevents the write (spec AC-8, AC-18).
- [x] A step failure raises `PipelineStepError` naming the step, with the original exception as its cause (spec AC-9).
- [x] A conversion submitted through `TaskRunner` yields `succeeded`, `cancelled`, or `failed` as specified (spec AC-19).
- [x] `pipeline.py` depends only on the standard library and the #40 progress module, and neither new module performs I/O or builds objects at import time (spec AC-1, AC-24).

### Conversion-flow maintainer

- [x] Pipelines are built only from valid step lists; each invalid list raises its specific configuration error at construction, in the stated rule order (spec AC-2, AC-3, AC-4, AC-5, AC-6).
- [x] Step composition is verified by exhaustive ordering tests (spec AC-6, AC-7) and by property-based tests that state their properties explicitly for step composition, construction validation, request validation, and the pure filter steps (spec AC-33).
- [x] Property-based tests are deterministic and read or write no file through Hypothesis, and the Hypothesis tool cache `.hypothesis/` is ignored through `/.hypothesis/` in `.gitignore` so that no `.hypothesis` path appears in `git status` after the test run (spec AC-34).
- [x] `hypothesis` is added only to the development dependency group, with `poetry.lock` consistent and runtime dependencies unchanged (spec AC-32).
- [x] Each built-in step and the default loader and writer are tested in isolation without files (spec AC-13, AC-14, AC-15, AC-23).
- [x] The default pipeline produces output text identical to `ConvertTab.run_conversion` for each case in the spec test matrix (spec AC-20, AC-21).
- [x] The code documents step purity, the location of I/O, the absence of a production caller, and the duplicated Tk sequence (spec AC-22).
- [x] No existing production file, Tk file, runtime dependency, or CI workflow changes; the only change to `pyproject.toml` and `poetry.lock` is the `hypothesis` development dependency; the only change to `.gitignore` is the line `/.hypothesis/`; and no suppression or coverage exclusion is added (spec AC-25, AC-32).
- [x] Each new production file meets 85% line and 75% branch coverage, repository totals meet the `CLAUDE.md` thresholds, and file sizes stay below the guidance tier (spec AC-26, AC-27, AC-29).
- [x] Black, Ruff, Pyright strict, and the full test suite pass in one clean pass, and workflow `CI` succeeds on the pull request head (spec AC-28, AC-31).
- [x] The pull request body states that the Tk interface is unchanged, that the pipeline has no production caller yet, and that `hypothesis` is a new development dependency (spec AC-30).

## Non-Goals

- No change to the Tk interface; `ConvertTab` does not call the pipeline.
- No declarative or versioned configuration format.
- No pipeline for the merge flow (load, match, manual edits, apply, save).
- No `DataSession` cache use in the conversion loader.
- No nested per-transaction progress inside the `load` step.
- No relocation of `quicken_helper/gui_viewers/helpers.py` functions.
- No new runtime dependency; the only new dependency is `hypothesis` in the development group.
