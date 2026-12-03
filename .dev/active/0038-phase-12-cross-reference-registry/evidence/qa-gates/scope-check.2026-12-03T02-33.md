# Scope and Hygiene Checks ([P4-T4])

Timestamp: 2026-12-03T02-33
Command: sh SCRATCH/issue-38-scope.sh (git diff --name-status BASE; git status --porcelain; git diff --name-status BASE -- tests/; git diff --name-only BASE -- <never-edited paths>; grep of quicken_helper/ and of the registry module; token counts against git show BASE:<path>; wc -l of touched files), plus Glob of each new test basename across tests/
EXIT_CODE: 0
Output Summary: Changed files outside the feature folder and `.claude/agent-memory/` are exactly `quicken_helper/controllers/match_session.py`, `quicken_helper/controllers/category_match_session.py`, `tests/controllers/test_category_match_session.py` (modified) and the untracked `quicken_helper/controllers/cross_reference_registry.py`, `tests/controllers/test_cross_reference_registry.py`, `tests/controllers/test_match_session_registry.py`. Never-edited paths: no diff and no porcelain entry. `_pairs_ix|_auto_pairs_cache|used_excel` Grep of `quicken_helper/`: no match. Registry Greps for `open(`, `logging`, `tkinter`, `pandas`: 0 each; imports are `__future__` and `collections.abc` only. No suppression or temp-file token count increased. Every touched file at or below 800 logical lines; new test files below 500; `tests/controllers/test_category_match_session.py` 469 (below 700). Each new basename matches one path. BASE is `git merge-base origin/main HEAD`.

## Changed Files

`git diff --name-status BASE` (tracked):

```text
M	.claude/agent-memory/prd-feature/MEMORY.md
M	.claude/agent-memory/task-researcher/MEMORY.md
A	.dev/active/0038-phase-12-cross-reference-registry/... (feature folder: issue, plan, research, spec, user story, evidence)
R089	.dev/potential/2026-12-02-phase-12-cross-reference-registry.md	.dev/potential/promoted/2026-12-02-phase-12-cross-reference-registry.md
M	quicken_helper/controllers/category_match_session.py
M	quicken_helper/controllers/match_session.py
M	tests/controllers/test_category_match_session.py
```

`git status --porcelain` adds, outside the feature folder and `.claude/agent-memory/`, the untracked files:

```text
?? quicken_helper/controllers/cross_reference_registry.py
?? tests/controllers/test_cross_reference_registry.py
?? tests/controllers/test_match_session_registry.py
```

Note: the `.dev/potential/` rename is the promotion record committed before this run (commit "add promotion records"); it is a feature-tracking Markdown move, not a code or test change.

## Tests Diff (AC-13)

`git diff --name-status BASE -- tests/`: `M tests/controllers/test_category_match_session.py` only; the two new test files are untracked additions. No existing test file other than `tests/controllers/test_category_match_session.py` is modified or deleted.

## Never-Edited Paths (AC-26)

`git diff --name-only BASE --` and `git status --porcelain --` over `quicken_helper/controllers/__init__.py`, `quicken_helper/controllers/data_session.py`, `quicken_helper/gui_viewers/merge_tab.py`, `tests/gui_viewers/test_merge_tab.py`, `quicken_helper/gui_viewers/scaling.py`, `quicken_helper/gui_viewers/app.py`, `quicken_helper/gui_viewers/convert_tab.py`, `pyproject.toml`, `poetry.lock`, `config/file-size-baseline.json`, `.github/`: empty output for both.

## Greps

- AC-12: `grep -rnE "_pairs_ix|_auto_pairs_cache|used_excel" quicken_helper/ --include=*.py`: no match (exit 1).
- AC-11: `quicken_helper/controllers/cross_reference_registry.py`: `open(` 0, `logging` 0, `tkinter` 0, `pandas` 0. Import lines: `from __future__ import annotations`, `from collections.abc import Hashable, Iterable` (standard library only).

## Suppression and Temp-File Tokens (AC-25)

Tokens: `# noqa`, `# type: ignore`, `# pragma: no cover`, `# pyright:`, `tmp_path`, `tmp_path_factory`, `tempfile`.

| File | Counts BASE -> now |
|---|---|
| quicken_helper/controllers/match_session.py | all 0 -> 0 |
| quicken_helper/controllers/category_match_session.py | all 0 -> 0 |
| tests/controllers/test_category_match_session.py | `# type: ignore` 4 -> 4 (pre-existing); all others 0 -> 0 |
| quicken_helper/controllers/cross_reference_registry.py (new) | all 0 (compared with zero) |
| tests/controllers/test_cross_reference_registry.py (new) | all 0 (compared with zero) |
| tests/controllers/test_match_session_registry.py (new) | all 0 (compared with zero) |

Added diff lines matching `omit` or `exclude` occur only in feature-folder Markdown prose (plan, spec); no coverage configuration, `pyproject.toml`, or dependency change exists.

## Logical Line Counts (AC-25, Pre-Mortem `File size`)

| File | Lines | Bound |
|---|---|---|
| quicken_helper/controllers/match_session.py | 463 | <= 800 (below 500) |
| quicken_helper/controllers/category_match_session.py | 177 | <= 800 |
| quicken_helper/controllers/cross_reference_registry.py | 242 | <= 800 |
| tests/controllers/test_category_match_session.py | 469 | < 700 (below 500; no guidance note needed) |
| tests/controllers/test_cross_reference_registry.py | 486 | < 500 |
| tests/controllers/test_match_session_registry.py | 266 | < 500 |

## New Test Basenames (AC-25 uniqueness rule)

- Glob `tests/**/test_cross_reference_registry.py`: one match, `tests/controllers/test_cross_reference_registry.py`.
- Glob `tests/**/test_match_session_registry.py`: one match, `tests/controllers/test_match_session_registry.py`.
