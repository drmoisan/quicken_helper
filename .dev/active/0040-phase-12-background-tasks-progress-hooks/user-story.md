# `phase-12-background-tasks-progress-hooks` — User Story

- Issue: #40
- Owner: repository owner
- Status: Ready for planning
- Last Updated: 2026-12-03
- Work Mode: full-feature
- Spec: `.dev/active/0040-phase-12-background-tasks-progress-hooks/spec.md`

## Story Statement

- As the developer of the future Python sidecar for the replacement GUI, I want long-running loads and matching to report progress and accept cancellation through toolkit-independent objects, and I want a task runner that runs them on an executor and delivers a success, failure, or cancellation outcome, so that the sidecar can run them off its request loop, show progress, and cancel them without leaving a session half-updated.
- As a maintainer of the controllers, I want the progress and cancellation hooks to be optional keyword parameters with no-op defaults, and I want cancellation to leave session state unchanged, so that existing callers, including the Tk tabs, keep their current behavior and the hooks are covered by deterministic unit tests.

## Problem / Why

The remediation roadmap `docs/code-remediation-phase-5-12.md` (archived by issue #22 as `docs/archive/code-remediation-phase-5-12.archive.md`) left Phase 12.2, "Backgroundable tasks / progress hooks", not started. Loading and matching run synchronously on the caller's thread, give no progress feedback, and cannot be cancelled. The Tk interface is to be replaced by a React shell with a Python sidecar, so the hooks must not depend on a GUI toolkit. The scope decisions and their reasons are in `## Scope Revisions` of `spec.md`.

## Personas & Scenarios

- Persona: sidecar developer
  - Builds the Python process that serves the replacement GUI.
  - Cares about a stable, toolkit-independent API for progress, cancellation, and task outcomes.
  - Constraint: the sidecar owns its own event loop and must marshal reporter calls and outcomes onto it; sessions hold no locks.
  - Goal: start a QIF load, an Excel load, or an auto-match in the background, show progress, and cancel on request.
  - Frustration today: every operation blocks its caller and exposes no progress or cancellation point.
- Persona: controllers maintainer
  - Maintains `quicken_helper/controllers/` and the QIF parser.
  - Cares about unchanged behavior for existing callers, small diffs, per-file coverage, and file-size limits.
  - Constraint: tests must be deterministic, with no real threads, sleeps, wall-clock reads, or temporary files.
  - Goal: add the hooks without touching the Tk tabs and keep every existing test passing apart from the named stub signature updates.
- Scenario: background QIF load with cancellation (sidecar developer)
  - Trigger: the user selects a large QIF file in the replacement GUI.
  - Steps: the sidecar creates a thread-safe reporter that posts to its loop, submits `session.load_qif(path, progress=..., cancellation=...)` through a `TaskRunner`, and registers a done callback. The reporter receives `start` with the entry count and one `advance` per entry. The user presses cancel; the sidecar calls `TaskHandle.cancel()`.
  - Decision point: the parse observes the token before the next entry, raises `OperationCancelledError`, and the reporter receives `finish` once.
  - Outcome: the callback receives `TaskOutcome(status="cancelled")`, and the session still holds its previous QIF data.
- Scenario: re-running auto-match after manual pairing (controllers maintainer)
  - Trigger: a caller runs `MatchSession.auto_match` with a cancellation token after creating manual pairs.
  - Steps: the matcher reports `start` with the bank transaction count and one `advance` per bank transaction; the token is cancelled midway.
  - Outcome: `pair_indices()` still contains the manual pairs, because links are computed into a local registry and committed only after the loop completes.

## Acceptance Criteria

### Sidecar developer

- [ ] I can implement `ProgressReporter` and use `NULL_PROGRESS`, `CancellationToken`, `check_cancelled`, and `OperationCancelledError` from `quicken_helper/utilities/progress.py`, with the contract in spec `### Progress reporter contract` and `### Cancellation token contract` (spec AC-1, AC-2).
- [ ] I can submit an operation through `TaskRunner` and receive `succeeded`, `failed` (with the original exception object), or `cancelled` outcomes, including cancellation before start and during a run (spec AC-3, AC-4, AC-5, AC-6).
- [ ] I can read an outcome without blocking and register a done callback that runs once, whether the task is pending or already done, and I can supply my own token (spec AC-7, AC-8, AC-9).
- [ ] I can create a thread-pool runner through `create_thread_pool_runner` and shut it down (spec AC-10).
- [ ] I can pass a reporter and a token to `DataSession.load_qif`, `DataSession.load_excel`, and `MatchSession.auto_match`, and receive `start`, one `advance` per item, and one `finish` on every exit path (spec AC-11, AC-12, AC-14, AC-15, AC-16).
- [ ] The docstrings tell me which thread calls my reporter and my callback, and that a session must be owned by one in-flight task (spec AC-20).

### Controllers maintainer

- [ ] Callers that omit the new parameters get unchanged results, and existing tests pass with only the named stub signature updates (spec AC-19).
- [ ] Cancellation leaves `DataSession` fields and the `MatchSession` registry unchanged, and cancellation is not converted into a parse error or logged as a load failure, with regression tests recorded as failing before the change (spec AC-13, AC-14, AC-15, AC-17).
- [ ] A reporter that raises does not corrupt session state and is not silently swallowed by the hooks (spec AC-18).
- [ ] Tests are deterministic, create no temporary files, and no module starts a thread or creates an executor at import (spec AC-21, AC-22).
- [ ] The change touches no Tk file, workflow, or dependency manifest, and adds no suppression or coverage exclusion (spec AC-23).
- [ ] Each new or modified production file meets 85% line and 75% branch coverage, repository totals meet the thresholds in `CLAUDE.md`, the toolchain passes, and file sizes stay within the limits stated in spec AC-27 (spec AC-24, AC-25, AC-26, AC-27).
- [ ] The pull request body states that the Tk interface is unchanged and still blocks, and workflow `CI` is green on the pull request head (spec AC-28, AC-29).

## Non-Goals

- Tk wiring, including any change under `quicken_helper/gui_viewers/`.
- Progress or cancellation for export, conversion, apply-and-save, and category matching.
- A production caller of `TaskRunner`; the sidecar is a later issue.
- Locking or other thread-safety inside `DataSession` and `MatchSession`.
- Removing the duplicate QIF file read in `qif_loader.py`.

## Follow-ups

The follow-up list for the orchestrator is in `## Follow-ups (for the orchestrator)` of `spec.md`.
