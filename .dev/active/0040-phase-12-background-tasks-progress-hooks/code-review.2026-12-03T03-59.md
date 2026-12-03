# Code Review: Phase 12.2 Progress and Cancellation Hooks, Thin Task Runner (#40)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0040-phase-12-background-tasks-progress-hooks`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 40.
**Base Branch:** `origin/main` (merge base `223ccbfba582e7c287b9cd189c1b232282d2b6f5`)
**Head Branch:** `feature/phase-12-background-tasks-progress-hooks-40` (reviewed head `a5d027fae045f82ea0129d94deacc948c60aa760`, pull request #41)
**Review Type:** First review

---

## Executive Summary

The branch adds a toolkit-independent progress and cancellation module, a thin task runner over an injected `concurrent.futures.Executor`, and optional `progress` and `cancellation` keyword parameters on QIF parsing, Excel row loading, `DataSession.load_qif` / `load_excel`, and `MatchSession.auto_match`. Evidence reviewed: the full diff from `223ccbf` to `a5d027f`; the complete new modules `progress.py` and `task_runner.py`; the full production diffs of the five modified modules and the surrounding code (`QifFileParserEmitter.parse` and `_parse`, `CrossReferenceRegistry.replace_all` and `snapshot`); all six new test files and the diffs of the two modified test files; the fail-before, pass-after, intentional-update, scope, coverage, static, follow-up, PR-body, and CI records; `artifacts/python/coverage.json` of the final run; `artifacts/pr_context.summary.txt` (generated at the reviewed head); and CI run 47031125482 (job list, head SHA, run log).

**What changed:**
- `progress.py` (new, 213 lines): `OperationCancelledError(Exception)`; `ProgressReporter` protocol (`start`, `advance`, `finish`); stateless `NullProgressReporter` and module-level `NULL_PROGRESS`; `CancellationToken` over a per-instance `threading.Event`; `check_cancelled(token | None)`.
- `task_runner.py` (new, 317 lines): `TaskOutcome[T]` (frozen), `_outcome_of` (cancelled future first, then `OperationCancelledError`, then other exception, then result), `TaskHandle[T]` (`cancel` sets the token then calls `future.cancel()`; non-blocking `outcome()`; `add_done_callback` through `Future.add_done_callback`), `InlineExecutor`, `TaskRunner`, `create_thread_pool_runner`.
- `qif_file_parser_emitter.py`: hooks stored by the constructor; `parse_transactions` wraps its entry loop in `start` / `try` / `check_cancelled`, `advance(1)` / `finally: finish()`.
- `qif_loader.py`: forwards the hooks; `load_transactions_with_stats` re-raises `OperationCancelledError` before its broad handler.
- `match_excel.py`: `load_excel_rows` checks the token before and after `read_excel_df`, then wraps the row loop in the same hook shape; `OperationCancelledError` is re-raised before the `log.exception` handler.
- `data_session.py`: forwards the hooks; fields are assigned only after the loader (and, for Excel, grouping and mapping) returns.
- `match_session.py`: `auto_match` builds a local `CrossReferenceRegistry[int, int]` inside the hooked loop and commits it with `self._links.replace_all(proposed.snapshot())` after the `finally`; candidate selection moves to `_best_candidate`.

**Top 3 risks:**
1. The PR body states that the default branch is `master` and that issue #40 is closed by hand; the default branch is `main`, so the statement is inaccurate (Minor).
2. Several records (CI evidence, PR-body record, AC-28 and AC-29 check-offs, user-story check-off) are uncommitted at the reviewed head (Info).
3. A QIF parse with zero transaction entries, or without a transaction section, never checks the token; a pre-cancelled token yields a successful load in that case. This is consistent with the specified check points and is low impact (Info).

**PR readiness recommendation:** **Ready** — no blocking finding; CI is green at the reviewed head. The items below are records housekeeping and optional follow-ups.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | pull request #41 body; `.dev/active/0040-phase-12-background-tasks-progress-hooks/evidence/other/pr-body.2026-12-03T03-55.md` | `## GitHub Auto-close` | The body states "The default branch of the repository is `master`, so the closing keyword does not link automatically. Issue #40 is closed by hand after merge." `gh repo view drmoisan/quicken_helper --json defaultBranchRef` returns `main`, and the pull request targets `main`, so `Closes #40` links normally. | Replace the paragraph with the plain `Closes #40` line, or state that the closing keyword applies because the target is the default branch. | Accuracy of the merge record. | `gh repo view` (reviewer run); `gh pr view 41 --json body,baseRefName` |
| Info | `.claude/agent-memory/task-researcher/project_default_branch_master.md` | whole file | The committed note records the default branch as `master` "as of 2026-12-02 (issue #24)". The current default branch is `main`. The note is the probable source of the PR-body statement above. | Update or remove the note in a later change. | Prevents the stale state from propagating to later PR bodies. | File read; `gh repo view` |
| Info | `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | `parse_transactions`, lines 666-677; `_parse`, lines 691-692 | The token is checked only inside the entry loop. With zero entries (`start(0)`, `finish()`) or with no `Transaction` section (no reporter call at all, tested as a control), a pre-cancelled token does not raise and `DataSession.load_qif` commits the result. The constructor docstring says "checked after ``start`` and before each transaction entry", which can be read as an additional check after `start`. Spec `### Cancellation token contract` lists the same check points, so behavior matches the spec. | Optional: add a `check_cancelled` before `start` (or after the file read in `parse_qif_unified_protocol`), or reword the docstring to "before each transaction entry". | A caller that cancels before a load of an empty file receives a success; no data is lost. | Code read; `test_text_without_transaction_section_makes_no_reporter_call`; `test_parse_with_zero_entries_reports_start_zero_and_finish` |
| Info | `quicken_helper/controllers/match_excel.py`, `match_session.py`, `qif_file_parser_emitter.py` | `progress.start` at lines 219, 362, 666 | `start` is called outside the `try`, so a reporter whose `start` raises receives no `finish`. The contract reads "finish ... on every exit path after start", and a raising `start` is reasonably not a completed start; the behavior is not stated or tested. | Optional: state in the `ProgressReporter` docstring that `finish` is not called when `start` raises. | Contract completeness for sidecar reporter authors. | Code read |
| Info | `quicken_helper/controllers/task_runner.py` | `InlineExecutor`, lines 188-230 | `shutdown` is the inherited no-op, so `submit` after `shutdown` still runs the callable; `ThreadPoolExecutor` raises `RuntimeError` in that case. The class docstring states that `shutdown` is the inherited no-op, and spec `### Task runner` does not require the stdlib behavior. | None required; consider a shut-down flag if the sidecar relies on post-shutdown rejection. | Behavioral parity between the two executors. | Code read |
| Info | `tests/controllers/test_task_runner.py`, `test_qif_loader_progress.py`, `test_match_excel_progress.py`, `test_match_session_progress.py`, `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_progress.py` | `RecordingReporter` (lines 35, 37, 30, 32, 24) and `_assert_events` | The recording reporter and the event assertion helper are defined five and four times with small variations (cancel hook, advance raise, finish raise). | Optional: move one configurable recorder and `_assert_events` into a shared test helper module under `tests/`. | Reusability principle in `general-code-change.md`; reduces drift between copies. | Grep of `tests/` |
| Info | `.dev/active/0040-phase-12-background-tasks-progress-hooks/` | working tree | `evidence/qa-gates/ci-run.2026-12-03T03-55.md` and `evidence/other/pr-body.2026-12-03T03-55.md` are untracked; AC-28 and AC-29 in `spec.md` and the last item in `user-story.md` are checked only in the working tree. | Commit the records with these review artifacts and confirm CI on the resulting head. | CI-dependent check-off protocol. | `git status --short`; `git diff -- spec.md user-story.md` |

No Blocker, Major, or Warning finding. No covered file in the branch diff is at or above 700 logical lines (largest: `qif_file_parser_emitter.py` 697, `match_excel.py` 553, `match_session.py` 530, `tests/controllers/test_data_session.py` 517).

---

## Implementation Audit

### Python implementation audit (if applicable)

#### What changed well

- `finish` pairing. In each of the three hooked loops, `progress.start(...)` is immediately followed by `try:` and the loop, with `progress.finish()` in the `finally`. Every exit after `start` (normal completion, `OperationCancelledError` from `check_cancelled`, an exception from parsing or conversion, an exception from `advance`) passes through the `finally` once. No path calls `finish` without `start`: the Excel missing-column `ValueError` and both pre-loop token checks precede `start`; the parser has no early exit before `start`; `auto_match` has none either. On the success path a raising `finish` propagates and is not retried (tested for the parser and `auto_match`). A `finish` exception raised while another exception propagates chains it through `__context__` (tested).
- Check points. Parser: before each entry (line 671). Excel: before `read_excel_df` (line 201), after it and before `start` (line 203), and before each row (line 224). `auto_match`: before each bank transaction (line 368). These match spec `### Cancellation token contract`; the reads themselves are documented as not interruptible.
- State after cancellation or error:
  - `DataSession.load_qif`: `load_transactions_with_stats` is called before any assignment; an `OperationCancelledError` (re-raised by the loader) leaves `qif_path`, `qif_txns`, and `qif_stats` as they were. Other exceptions keep the existing conversion into a `ParseStats` error, which is committed as before (spec `### Reporter exceptions`).
  - `DataSession.load_excel`: rows, groups, and transactions are all computed before the four assignments, so any exception leaves every field unchanged.
  - `MatchSession.auto_match`: the session registry is not touched until `replace_all` after the `finally`; `replace_all` validates its full input before mutating and the local registry is one-to-one by construction, so the commit cannot fail part-way. A raising `finish` on the success path propagates before the commit (tested). The equivalence with the previous implementation holds: the previous code cleared `self._links` first and filtered candidates by `self._links.has_right`; the new code filters by the fresh local registry, which at each step holds exactly the pairs accepted so far in the run. Scoring, tie-break, and threshold logic are unchanged (`_best_candidate`); the return value is `self.pairs` after the commit.
- `load_transactions_with_stats` and `load_excel_rows`: `except OperationCancelledError: raise` precedes the broad handler, so cancellation is neither converted nor logged. The fail-before record for the loader shows the previous conversion.
- Thread-safety statements versus implementation:
  - `CancellationToken`: `cancel()` is `Event.set()` and `is_cancelled` / `raise_if_cancelled` read `Event.is_set()`; both are thread-safe and the flag is never cleared, matching the docstring.
  - `TaskHandle`: holds only the future and the token, both assigned in `__init__` and never reassigned. `cancel()` sets the token before `future.cancel()`, so under a thread pool either the future is cancelled before it starts (operation never runs) or the operation is already running and observes the token at its next check point; both match the docstring. `outcome()` checks `done()` first; on a done future `exception()` and `result()` do not block, and a cancelled future is decided before `exception()` is called (which would raise `CancelledError`).
  - `add_done_callback`: delegates to `Future.add_done_callback`, which runs the callback immediately on the calling thread when the future is done and otherwise on the completing thread, and logs callback exceptions. The docstring states exactly this, including the case of a task cancelled before it started (the callback runs on the thread that calls `cancel()`).
  - `ProgressReporter`, `TaskRunner`, `DataSession`, `MatchSession`: the docstrings state that reporters are called on the operation's thread without a lock and that a session is owned by at most one in-flight task; the implementations hold no lock and do not claim to.
- No thread or executor at import: module-level statements of `progress.py` are imports, definitions, and `NULL_PROGRESS = NullProgressReporter()` (stateless, no token). `task_runner.py` has imports, definitions, a type alias, and a string constant. `ThreadPoolExecutor` is constructed only inside `create_thread_pool_runner`. `tests/test_import_side_effects.py` passes in the final run and CI.
- `InlineExecutor.submit` follows `_WorkItem.run` (`set_running_or_notify_cancel`, call, `set_result` / `set_exception`) and catches `BaseException` at the executor boundary, as the spec requires and the docstring states.

#### Typing and API notes

- New public API: `quicken_helper.utilities.progress` (six names) and `quicken_helper.controllers.task_runner` (`TaskStatus`, `TaskOutcome`, `TaskHandle`, `InlineExecutor`, `TaskRunner`, `create_thread_pool_runner`).
- Changed public API: keyword-only parameters with defaults on seven entry points; no positional signature changes; `IParserEmitter.parse` unchanged.
- PEP 695 syntax throughout (`TaskOutcome[T]`, `submit[**P, T]`, `type TaskStatus`); Pyright strict accepts the `Executor.submit` override signature.

#### Error handling and logging

- No new log statement. The existing `log.exception` in `load_excel_rows` is kept for every non-cancellation error, including a reporter error (tested: one ERROR record).
- `TaskHandle.outcome()` raises `RuntimeError` for a pending task rather than blocking.

#### Scope revisions

The reviewer checked the factual basis of the revisions in spec `## Scope Revisions` against the head: no file under `quicken_helper/gui_viewers/` or `.github/` is in the diff; `merge_tab.py` and `tests/gui_viewers/test_merge_tab.py` are listed in `config/file-size-baseline.json` and untouched; `TaskRunner` and `create_thread_pool_runner` have no import or call in `quicken_helper/` outside `task_runner.py`; the only other mentions are the thread-safety sentences in the `DataSession` and `MatchSession` class docstrings (Grep); `CategoryMatchSession.auto_match` has no hook parameters; the export, conversion, and apply-and-save paths are unchanged. Each deferred item is recorded in `evidence/other/follow-ups.2026-12-03T03-47.md`.

---

## Test Quality Audit

The new tests assert complete reporter event sequences (`start` total and non-empty label, exact `advance(1)` count, single trailing `finish`), exception identity for reporter errors, `__context__` chaining, outcome equality including `value` and `error`, operation call counts for a task cancelled before start, token and reporter identity through `submit` and the session forwarders, and session state identity (`is`) after a cancelled reload. Hooked-versus-unhooked equality is asserted for the parser (`to_dict()` and object equality), Excel rows, and `auto_match` pairs. Fail-before records show `DID NOT RAISE` for the loader re-raise and `assert [(0, 0)] == [(2, 2)]` for the `auto_match` interruption against the unmodified modules, with labelled controls passing.

Determinism: no test starts a thread. `ManualExecutor` reproduces the future lifecycle deterministically; the factory tests replace `ThreadPoolExecutor` with a recording subclass or construct the real pool without `submit` and shut it down. No sleep, timed wait, wall-clock read, or temporary file (reviewer added-line scan).

Intentional test updates: the reviewer diff shows exactly three changed existing lines, each widening a test-double signature with `**_kwargs: object`; no assertion is changed.

### Reviewed test and QA artifacts

- `tests/utilities/test_progress.py` (140 lines), `tests/controllers/test_task_runner.py` (487), `tests/controllers/test_qif_loader_progress.py` (256), `tests/controllers/test_match_excel_progress.py` (320), `tests/controllers/test_match_session_progress.py` (322), `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_progress.py` (267), and the diffs of `tests/controllers/test_data_session.py` and `tests/controllers/test_qif_loader_protocol.py`.
- `evidence/regression-testing/fail-before.qif-loader.2026-12-03T03-30.md`, `pass-after.qif-loader.2026-12-03T03-34.md`, `fail-before.auto-match.2026-12-03T03-41.md`, `pass-after.auto-match.2026-12-03T03-42.md`.
- `evidence/qa-gates/final-qc-python-static.2026-12-03T03-44.md`, `final-qc-pytest.2026-12-03T03-44.md`, `coverage-per-file.2026-12-03T03-45.md`, `scope-check.2026-12-03T03-46.md`, `ci-run.2026-12-03T03-55.md`; `evidence/other/intentional-test-updates.2026-12-03T03-30.md`, `follow-ups.2026-12-03T03-47.md`, `pr-body.2026-12-03T03-55.md`.

### Quality assessment prompts

- **Determinism:** no threads, clocks, randomness, or file access; fixed dates and amounts.
- **Isolation:** function-scoped `monkeypatch` and `caplog`; each test builds its own objects.
- **Speed:** 1014 tests in 13.11 s in CI.
- **Diagnostics:** event-list assertions print the full recorded list on failure.
- **Location:** all test files are in the mirrored `tests/` tree; none is colocated with production code.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | No credentials or tokens in the diff; the 20 agent-memory files contain no secret or absolute host path (reviewer scan of added lines). |
| No unsafe subprocess or command construction | ✅ PASS | No subprocess use added. |
| Input validation at boundaries | ✅ PASS | `max_workers` below 1 is rejected by `ThreadPoolExecutor` (tested); missing Excel columns still raise `ValueError` before any reporter call (tested). |
| Error handling remains explicit | ✅ PASS | Cancellation re-raised ahead of the two existing broad handlers; the only new broad handler is the documented executor boundary in `InlineExecutor.submit`. |
| Configuration / path handling is safe | ✅ PASS | `pyproject.toml`, `poetry.lock`, `config/file-size-baseline.json`, and `.push-down-manifest.json` unchanged; no coverage `omit` or `exclude`; added-line scan finds no `noqa`, `type: ignore`, `pyright: ignore`, or `pragma`. |
| CI workflow change | N/A | `.github/` unchanged. |
| Documentation accuracy and tone | ✅ PASS | Docstrings match the traced behavior; records are factual and neutral. The PR-body auto-close paragraph is inaccurate (Minor finding). |

---

## Research Log

No external research was required. The reviewer read both new modules in full and every production hunk with its surrounding code, traced each exit path of the three hooked loops, read `CrossReferenceRegistry.replace_all` and `snapshot`, read all new test files and the modified test diffs, cross-read the totals, per-file summaries, and `missing_lines` of `artifacts/python/coverage.json`, re-counted logical lines of every changed Python file, scanned the added lines for suppression, timing, thread, and temporary-file tokens, checked the agent-memory paths against `.push-down-manifest.json`, and confirmed the PR head, CI jobs, CI log lines, the PR body, and the repository default branch with `gh`.

---

## Verdict

Each hooked operation calls `finish` exactly once for every `start` and never without `start`; the token is checked at the specified points; `DataSession` fields and the `MatchSession` registry are unchanged when a call raises; the thread-safety statements of `CancellationToken`, `TaskHandle`, and the done-callback match their implementations; no module creates a thread, executor, or token at import; and the tests are deterministic and free of sleeps, real threads, wall-clock reads, temporary files, and suppressions. Every new and modified production file meets the 85% line and 75% branch thresholds with every added line covered, and CI is green at `a5d027fae045f82ea0129d94deacc948c60aa760`. No blocking finding.
