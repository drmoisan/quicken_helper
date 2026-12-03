# Scope, Dependency, Import, Determinism, and Size Checks

Timestamp: 2026-12-03T05-38
Command: sh SCRATCH/issue-42-scope.sh. The script runs:
- `git diff --name-status BASE` and `git status --porcelain --untracked-files=all`.
- `git diff --name-only BASE --` over the never-edited paths.
- `SCRATCH/issue-42-depcheck.sh`, which covers the `pyproject.toml` diff, the lock comparer against `SCRATCH/issue-42-base-poetry.lock`, `poetry check --lock`, the `.gitignore` diff, and `git check-ignore -v .hypothesis/constants`.
- The suppression-token Grep, `SCRATCH/issue-42-imports.py` over `pipeline.py`, the determinism and storage Grep, the `.submit(` Grep, and the property-module counts.
- `SCRATCH/issue-42-modlevel.py`, line counts, and basename uniqueness.

EXIT_CODE: 0
Output Summary: every acceptance item of [P4-T4] holds.
- The changed files match the expected set.
- The never-edited diff lists nothing.
- No suppression token appears in any new file, and the helper has 0 tokens, equal to `BASE`.
- The `pyproject.toml` diff is the single `hypothesis` line, and the lock comparer prints `ADDED` lines only.
- The `.gitignore` diff is the single added line `/.hypothesis/`, and `git check-ignore -v` names that pattern.
- The import lister prints no `OTHER` line.
- The determinism and storage Grep has 0 matches, and the only `.submit(` targets an `InlineExecutor` runner.
- The property-module counts are equal.
- The module-level statements build nothing.
- Every new file and the helper are below 500 lines, and each new basename matches one path.

`BASE` = `5d3556497d5d8f0f99818ed6a211a2f968269ecc` (`git merge-base origin/main HEAD`).

## Changed Files (AC-25)

Tracked changes against `BASE` (`git diff --name-status BASE`), outside `FEATURE` and `.claude/agent-memory/`:

| Status | Path |
|---|---|
| M | `.gitignore` |
| M | `poetry.lock` |
| M | `pyproject.toml` |
| M | `tests/gui_viewers/headless_tk.py` |
| R089 | `.dev/potential/2026-12-02-phase-12-configurable-pipelines.md` -> `.dev/potential/promoted/2026-12-02-phase-12-configurable-pipelines.md` (committed by `3ad60da` during promotion, before execution; not a change made by this run) |

Untracked new files (`git status --porcelain`):
- Production (2): `quicken_helper/controllers/pipeline.py`, `quicken_helper/controllers/conversion_pipeline.py`.
- Test (6, with the recorded test-file contingency):
  - `tests/controllers/test_pipeline.py`
  - `tests/controllers/test_pipeline_properties.py`
  - `tests/controllers/test_conversion_pipeline.py`
  - `tests/controllers/test_conversion_pipeline_run.py`
  - `tests/controllers/test_conversion_pipeline_properties.py`
  - `tests/gui_viewers/test_convert_tab_pipeline_parity.py`

Other changes are under `FEATURE` (plan, spec, user story, and evidence) and `.claude/agent-memory/`.

## Never-Edited Paths

`git diff --name-only BASE -- quicken_helper/ .github/ tests/gui_viewers/test_merge_tab.py tests/gui_viewers/test_convert_tab.py config/file-size-baseline.json CLAUDE.md` printed nothing (0 lines). The only untracked entries under `quicken_helper/` are the two new production files.

## Dependency (AC-32)

- `git diff BASE -- pyproject.toml`: one added line, `hypothesis = "^6.170.27"`, under `[tool.poetry.group.dev.dependencies]`.
- Lock comparer: `ADDED hypothesis 6.170.27` and `ADDED sortedcontainers 2.4.0` (a dependency of hypothesis). It reports no `REMOVED` or `CHANGED` line, so no already-locked version changed.
- `git diff --stat BASE -- poetry.lock`: 127 insertions and 1 deletion (the `content-hash` line).
- `poetry check --lock`: exit 0, with the same warning about `[tool.poetry.dependencies]` as at baseline.
- Installed version: `hypothesis 6.170.27`. CI installs the dev group (`poetry install --with dev,lint` and `poetry install --with dev`), so the dependency is available there.

## `.gitignore` (AC-25, AC-34)

`git diff BASE -- .gitignore` shows one added line, `/.hypothesis/`, after `/.pytest_cache/`, and no removed line. `git check-ignore -v .hypothesis/constants` prints `.gitignore:22:/.hypothesis/	.hypothesis/constants` (exit 0).

## Suppression Tokens (AC-25)

The Grep for `# noqa`, `# type: ignore`, `# pragma: no cover`, and `# pyright:` gives:
- 0 in each of the 2 new production files and the 6 new test files.
- 0 in `tests/gui_viewers/headless_tk.py`, both now and at `BASE`.

## Imports of `pipeline.py` (AC-1)

The import lister prints:
- `__future__`, `collections.abc`, `dataclasses`, and `typing` as `stdlib`.
- `quicken_helper.utilities.progress` as `allowed`.

It prints no `OTHER` line.

## Determinism and Storage (AC-23, AC-34)

- The Grep of the 6 new test files and the helper for `time.sleep`, `threading.Thread`, `datetime.now`, `time.time`, `monotonic`, `perf_counter`, `timeout=`, `tmp_path`, `tmpdir`, `tempfile`, `ThreadPoolExecutor`, `create_thread_pool_runner`, `HYPOTHESIS_STORAGE_DIRECTORY`, `register_profile`, `storage_directory`, and `ExampleDatabase` has 0 matches.
- `.submit(` calls: one, at `tests/controllers/test_conversion_pipeline_run.py:438`, on `task_runner.TaskRunner(task_runner.InlineExecutor())` (line 437).
- Property modules:
  - `test_pipeline_properties.py`: `@given(` 5 and settings line 5.
  - `test_conversion_pipeline_properties.py`: `@given(` 4 and settings line 4.
- `.hypothesis` lines in `git status --porcelain` after the [P4-T2] run: 0. The only line that contains the text `hypothesis` is the agent-memory file `project_hypothesis_storage_writes.md`.

## Module-Level Statements (AC-24)

- `pipeline.py`: module docstring, imports, two `type` aliases, class definitions, and function definitions.
- `conversion_pipeline.py`: module docstring, imports, `type` aliases, `frozenset` constants, the default name and step-name tuple, the QFX suffix tuple, two dataclasses, two `type` aliases, and function definitions.

Neither module builds a pipeline, token, executor, thread, or logging handler at import, and `tests/test_import_side_effects.py` passed in [P4-T2].

## Sizes (AC-29)

| File | Lines |
|---|---|
| `quicken_helper/controllers/pipeline.py` | 496 |
| `quicken_helper/controllers/conversion_pipeline.py` | 395 |
| `tests/controllers/test_pipeline.py` | 499 |
| `tests/controllers/test_pipeline_properties.py` | 281 |
| `tests/controllers/test_conversion_pipeline.py` | 305 |
| `tests/controllers/test_conversion_pipeline_run.py` | 499 |
| `tests/controllers/test_conversion_pipeline_properties.py` | 202 |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py` | 313 |
| `tests/gui_viewers/headless_tk.py` (modified) | 327 |

Every file is below 500 lines. Each new basename matches exactly one path under `quicken_helper/` and `tests/`.
