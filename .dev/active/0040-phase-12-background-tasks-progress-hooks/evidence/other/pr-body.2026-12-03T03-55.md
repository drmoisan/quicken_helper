## Suggested title

feat(controllers): add progress and cancellation support to long tasks

## Summary

- Adds a toolkit-independent progress and cancellation module, `quicken_helper/utilities/progress.py`: `ProgressReporter` (protocol), `NullProgressReporter`, `NULL_PROGRESS`, `CancellationToken`, `check_cancelled`, and `OperationCancelledError`.
- Adds a thin task runner, `quicken_helper/controllers/task_runner.py`, over an injected `concurrent.futures.Executor`. It delivers a `succeeded`, `failed`, or `cancelled` outcome and provides `InlineExecutor` and `create_thread_pool_runner`.
- Adds optional keyword-only `progress` and `cancellation` parameters to QIF parsing (through `DataSession.load_qif`), Excel row loading (through `DataSession.load_excel`), and `MatchSession.auto_match`.
- Cancellation leaves `DataSession` fields and the `MatchSession` pairing registry unchanged.
- The Tk interface is unchanged and still blocks during load, match, and convert. `TaskRunner` has no production caller until the planned Python sidecar exists.
- Verified locally: 1014 tests passed, 94.51% line coverage, 91.58% branch coverage, and Black, Ruff, and Pyright (strict) clean.

## Why

Phase 12.2 of the remediation roadmap, "Backgroundable tasks / progress hooks", was not started. Loading and matching run synchronously on the caller's thread, report no progress, and cannot be cancelled. The Tk interface is to be replaced by a React shell with a Python sidecar, so the hooks must not depend on a GUI toolkit. The sidecar needs to run loads and matching off its request loop, show progress, and cancel them without leaving a session half-updated. Scope decisions and their reasons are in `## Scope Revisions` of the feature spec.

## What Changed

### Core feature

- `quicken_helper/utilities/progress.py` (new): the reporter protocol, a stateless no-op reporter, a token over a per-instance `threading.Event`, and the cancellation check. Standard library only; no thread, executor, or token is created at import.
- `quicken_helper/controllers/task_runner.py` (new): `TaskStatus`, `TaskOutcome`, `TaskHandle`, `InlineExecutor`, `TaskRunner`, and `create_thread_pool_runner`. `TaskHandle.outcome()` never blocks and raises `RuntimeError` while the task is pending. `add_done_callback` runs once whether registered before or after completion.
- `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`: the parser reports one `advance` per transaction entry and checks the token before each entry.
- `quicken_helper/controllers/qif_loader.py`: forwards the hooks to the parser. `load_transactions_with_stats` re-raises `OperationCancelledError` instead of returning a `ParseStats` error; other exceptions still return a `ParseStats` error.
- `quicken_helper/controllers/match_excel.py`: `load_excel_rows` reports one `advance` per data row and supports cancellation before the read, after the read, and between rows. Cancellation paths do not call `log.exception`.
- `quicken_helper/controllers/data_session.py`: `load_qif` and `load_excel` forward the hooks. On cancellation, session fields equal their values before the call. A cache hit makes no reporter call.
- `quicken_helper/controllers/match_session.py`: `auto_match` reports one `advance` per bank transaction, including transactions with no candidate or a score below the threshold.

### Behavior notes

- The hooks are optional keyword parameters with no-op defaults. Behavior is unchanged when they are omitted.
- `auto_match` behavior changes on failure: the pairing registry is now unchanged when the call raises (cancellation, or an exception from the reporter). Before this change, an interruption midway could leave partial pairings.
- The QIF loader re-raises cancellation. It is not converted into a parse error or logged as a load failure.
- A reporter that raises is not swallowed by the hooks. `finish()` is called exactly once for each `start` on every exit path.
- The class docstrings of `DataSession` and `MatchSession` state that a session must not be used from two threads at once. The docstrings of `ProgressReporter`, `TaskRunner`, `TaskHandle.add_done_callback`, and `InlineExecutor.submit` state the thread-safety, callback-thread, and executor-boundary semantics.

### Tests

- New: `tests/utilities/test_progress.py`, `tests/controllers/test_task_runner.py`, `tests/controllers/test_qif_loader_progress.py`, `tests/controllers/test_match_excel_progress.py`, `tests/controllers/test_match_session_progress.py`, and `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_progress.py`.
- Extended: `tests/controllers/test_data_session.py` and stub signature updates in existing tests; no assertion in an existing test was altered.
- Tests use no `sleep`, no real threads, no wall-clock reads, and no temporary files. The runner is tested through `InlineExecutor` and a manual executor double. The thread-pool factory is tested only by construction and `shutdown()`.

### Docs and working notes

- Feature folder `.dev/active/0040-phase-12-background-tasks-progress-hooks/` (user story, spec, research, plan, evidence) and the promoted potential-work record.
- The first commit of the branch also adds 20 files under `.claude/agent-memory/`. These are agent working notes that had been staged earlier; they contain no production code.

## Architecture / How It Fits Together

- Operations accept an optional `ProgressReporter` and `CancellationToken`. The default reporter is `NULL_PROGRESS`; the default token is none, so `check_cancelled` is a no-op.
- A reporter receives `start(total, *, label)` once, `advance(1)` after each item, and `finish()` once on every exit path. `total` is `None` when the item count is not known before the loop.
- An operation checks the token before each item and raises `OperationCancelledError`. Session state is committed only after the operation completes.
- `TaskRunner.submit` wraps an operation on the injected executor and maps the result to a `TaskOutcome`: a returned value is `succeeded`, any other exception is `failed` with the same exception object, and a cancelled future or `OperationCancelledError` is `cancelled`.

## Verification

### Completed

Local results recorded in the feature evidence:

- Full pytest suite: 1014 passed, 0 failed (Phase 0 baseline: 941 passed; 73 tests added). Evidence: `.dev/active/0040-phase-12-background-tasks-progress-hooks/evidence/qa-gates/final-qc-pytest.2026-12-03T03-44.md`.
- Coverage: 94.51% line (4204/4448) and 91.58% branch (1229/1342), against thresholds of 85% and 75%. Each of the seven new or modified production files meets both thresholds, and no changed line lost coverage. Evidence: `.dev/active/0040-phase-12-background-tasks-progress-hooks/evidence/qa-gates/coverage-per-file.2026-12-03T03-45.md`.
- Black, Ruff (`--no-fix`), and Pyright (strict) clean. Evidence: `.dev/active/0040-phase-12-background-tasks-progress-hooks/evidence/qa-gates/final-qc-python-static.2026-12-03T03-44.md`.
- Scope check: no change to `quicken_helper/gui_viewers/`, `.github/`, `pyproject.toml`, or `poetry.lock`, and no added suppression or coverage exclusion. Evidence: `.dev/active/0040-phase-12-background-tasks-progress-hooks/evidence/qa-gates/scope-check.2026-12-03T03-46.md`.
- Regression tests for the loader re-raise and the `auto_match` mid-loop interruption were recorded as failing before the production change and passing after (`evidence/regression-testing/`).
- File size: `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` is now 697 lines, below the 700-line advisory tier.

### CI

Workflow `CI` runs on the pull request head. Its result is recorded after the run; it is not claimed here.

### Recommended

```text
poetry run black --check .
poetry run ruff check --no-fix
poetry run pyright
sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing
```

## Backward Compatibility / Migration Notes

- No public API is removed or renamed. The new parameters are optional keyword parameters, and existing callers, including the Tk tabs, behave as before.
- The Tk interface is unchanged: no file under `quicken_helper/gui_viewers/` is modified, and its operations still block the Tk thread during load, match, and convert.
- `TaskRunner` (`quicken_helper/controllers/task_runner.py`) has no production caller until the Python sidecar of the replacement GUI exists.
- Excluded operations: export, conversion, apply-and-save, and category matching receive no progress or cancellation hooks in this change.
- Behavior difference: when `auto_match` raises, the pairing registry is now unchanged. Callers that relied on partial pairings after a failure are not known in the repository.

## Risks and Mitigations

- Risk: the `auto_match` rewrite changes the failure path. Mitigation: the fail-before and pass-after records, and tests that compare pairs and `pair_indices()` with and without the hooks.
- Risk: hooks used from two threads on one session. Mitigation: the docstrings state the one-in-flight-task rule; enforcement belongs to the sidecar (follow-up 1).
- Risk: `TaskRunner` is unused in production, so thread-pool behavior is not exercised under real load. Mitigation: it is tested through deterministic doubles, and the factory is tested by construction and shutdown only.
- Rollback: revert the pull request. No dependency, workflow, or data format changes.

## Review Guide

1. `quicken_helper/utilities/progress.py` and `quicken_helper/controllers/task_runner.py` (new, self-contained).
2. `quicken_helper/controllers/match_session.py` (the failure-path change in `auto_match`).
3. `quicken_helper/controllers/qif_loader.py`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/controllers/match_excel.py`, and `quicken_helper/controllers/data_session.py`.
4. The new test files, then the extended `tests/controllers/test_data_session.py`.
5. Skim last: the feature folder under `.dev/active/0040-phase-12-background-tasks-progress-hooks/` and the 20 files under `.claude/agent-memory/` (working notes, no production code).

## Follow-ups

Recorded in `.dev/active/0040-phase-12-background-tasks-progress-hooks/evidence/other/follow-ups.2026-12-03T03-47.md`:

1. Sidecar wiring: connect `TaskRunner`, `ProgressReporter`, and `CancellationToken` to the sidecar, including marshaling onto its request loop and one in-flight task per session.
2. Export hooks for `io_service.write_qif` and `write_csv`, with a write-to-temporary-and-replace design.
3. Conversion hooks behind `ConvertTab.run_conversion`, after moving the steps out of the Tk tab.
4. Apply-and-save hooks for `apply_excel_splits` and `MergeTab._m_apply_and_save`, with a copy design.
5. Category matching hooks for `CategoryMatchSession.auto_match` and `fuzzy_autopairs`.
6. Remove the duplicate file read in `parse_qif_unified_protocol` and `load_transactions_with_stats`.
7. Optional split of `DataSession` loads into a compute step and a commit step.

## GitHub Auto-close

The default branch of the repository is `master`, so the closing keyword does not link automatically. Issue #40 is closed by hand after merge.

- Closes #40

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_011KVLXFZHdC4zGsTfypjJFh

