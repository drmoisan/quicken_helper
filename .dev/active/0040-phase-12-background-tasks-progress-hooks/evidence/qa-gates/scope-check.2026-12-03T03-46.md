# Scope, Determinism, and Size Checks — [P6-T4]

Timestamp: 2026-12-03T03-46
Command: sh SCRATCH/issue-40-scope.sh; then `git diff --name-only BASE -- <never-edited paths of ## Execution Terms>` and `git ls-files --others --exclude-standard` over the same directories
EXIT_CODE: 0
Output Summary: scope, determinism, import-time, suppression, size, and basename checks all pass (AC-19 scope part, AC-21, AC-22, AC-23, AC-27). BASE is `223ccbfba582e7c287b9cd189c1b232282d2b6f5` (`git merge-base origin/main HEAD`).

## Changed files (`git diff --name-status BASE` with `git status --porcelain`)

Outside `FEATURE` and `.claude/agent-memory/`, the changed files are exactly:

- Modified production (5): `quicken_helper/controllers/data_session.py`, `quicken_helper/controllers/match_excel.py`, `quicken_helper/controllers/match_session.py`, `quicken_helper/controllers/qif_loader.py`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`.
- Modified tests (2): `tests/controllers/test_data_session.py`, `tests/controllers/test_qif_loader_protocol.py`.
- Untracked production (2): `quicken_helper/utilities/progress.py`, `quicken_helper/controllers/task_runner.py`.
- Untracked tests (6): `tests/utilities/test_progress.py`, `tests/controllers/test_task_runner.py`, `tests/controllers/test_qif_loader_progress.py`, `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_progress.py`, `tests/controllers/test_match_excel_progress.py`, `tests/controllers/test_match_session_progress.py`.

The diff from BASE also lists `.dev/potential/2026-12-03-merge-tab-value-based-transaction-lookup.md` and the rename into `.dev/potential/promoted/`. Both come from the committed orchestrator commit `85e1156` (promotion records and the follow-up entry), which predates this execution. The working tree has no change under `.dev/potential/`, and this execution created or edited no `.dev/potential/` entry.

## Never-edited paths (`## Execution Terms`)

Paths: `quicken_helper/utilities/__init__.py`, `quicken_helper/gui_viewers/`, `.github/`, `tests/gui_viewers/test_merge_tab.py`, `pyproject.toml`, `poetry.lock`, `config/file-size-baseline.json`.

`git diff --name-only BASE -- <paths>`: no output (exit 0). Untracked files under `quicken_helper/gui_viewers/`, `.github/`, `config/`: none. `CLAUDE.md` is also absent from the diff.

## Suppression counts (BASE -> now)

| File | `# noqa` | `# type: ignore` | `# pragma: no cover` | `# pyright:` |
|---|---|---|---|---|
| `quicken_helper/controllers/data_session.py` | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| `quicken_helper/controllers/qif_loader.py` | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| `quicken_helper/controllers/match_excel.py` | 0 -> 0 | 1 -> 1 | 0 -> 0 | 0 -> 0 |
| `quicken_helper/controllers/match_session.py` | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| `tests/controllers/test_data_session.py` | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| `tests/controllers/test_qif_loader_protocol.py` | 0 -> 0 | 6 -> 6 | 0 -> 0 | 0 -> 0 |
| each of the 8 new files | 0 | 0 | 0 | 0 |

No count increases. The pre-existing counts in `match_excel.py` and `tests/controllers/test_qif_loader_protocol.py` are unchanged legacy lines.

## Determinism Grep (AC-21)

Pattern: `time\.sleep|threading\.Thread|datetime\.now|time\.time|monotonic|perf_counter|timeout=|tmp_path|tmpdir|tempfile`.

- The six new test files: no match.
- Added lines (`git diff -U0 BASE`) of `tests/controllers/test_data_session.py` and `tests/controllers/test_qif_loader_protocol.py`: no match.

`.submit(` calls in `tests/controllers/test_task_runner.py` and their runner's executor:

| Line | Runner |
|---|---|
| 166, 185, 214 | `TaskRunner(InlineExecutor())` (lines 163, 182, 211) |
| 239 | `TaskRunner(executor)`, `executor = ManualExecutor()` (line 236) |
| 259 | `TaskRunner(ManualExecutor())` (line 258) |
| 271, 325, 348 | `TaskRunner(InlineExecutor())` inline |
| 293 | `TaskRunner(executor)`, `executor = ManualExecutor()` (line 291) |
| 309 | `TaskRunner(executor)`, `executor = ManualExecutor()` (line 308) |
| 368, 369 | `TaskRunner(InlineExecutor())` (line 365) |
| 395, 397 | `TaskRunner(InlineExecutor())` (line 390) |

Every `.submit(` targets an `InlineExecutor` or `ManualExecutor` runner. The `create_thread_pool_runner` tests (lines 461, 476, 487) submit nothing; the pool class is replaced by a `ThreadPoolExecutor` subclass through `monkeypatch.setattr(task_runner, "ThreadPoolExecutor", RecordingPool)`, and those tests only construct the pool and call `shutdown`, so no worker thread starts.

## Module-level statements of the new modules (AC-22)

- `quicken_helper/utilities/progress.py`: imports, class and function definitions, and `NULL_PROGRESS: ProgressReporter = NullProgressReporter()` (a stateless object; not an executor, thread, or token).
- `quicken_helper/controllers/task_runner.py`: imports, class and function definitions, `type TaskStatus = Literal["succeeded", "failed", "cancelled"]`, and `_THREAD_NAME_PREFIX = "quicken_helper_task"`.

No module-level statement constructs an executor, a thread, or a token. The modified modules gain only imports at module level.

## Logical line counts (AC-27)

| File | Lines | Limit | Result |
|---|---|---|---|
| `quicken_helper/utilities/progress.py` (new) | 213 | < 500 | PASS |
| `quicken_helper/controllers/task_runner.py` (new) | 317 | < 500 | PASS |
| `tests/utilities/test_progress.py` (new) | 140 | < 500 | PASS |
| `tests/controllers/test_task_runner.py` (new) | 487 | < 500 | PASS |
| `tests/controllers/test_qif_loader_progress.py` (new) | 256 | < 500 | PASS |
| `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_progress.py` (new) | 267 | < 500 | PASS |
| `tests/controllers/test_match_excel_progress.py` (new) | 320 | < 500 | PASS |
| `tests/controllers/test_match_session_progress.py` (new) | 322 | < 500 | PASS |
| `quicken_helper/controllers/data_session.py` | 178 | < 700 | PASS |
| `quicken_helper/controllers/qif_loader.py` | 218 | < 700 | PASS |
| `quicken_helper/controllers/match_excel.py` | 553 | < 700 | PASS |
| `quicken_helper/controllers/match_session.py` | 530 | < 700 | PASS |
| `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | 697 | < 700 | PASS |
| `tests/controllers/test_data_session.py` | 517 | < 700 | PASS |
| `tests/controllers/test_qif_loader_protocol.py` | 276 | < 700 | PASS |

## New basenames across `tests/`

Each new test basename matches exactly one path: `test_progress.py`, `test_task_runner.py`, `test_qif_loader_progress.py`, `test_qif_file_parser_emitter_progress.py`, `test_match_excel_progress.py`, `test_match_session_progress.py`.
