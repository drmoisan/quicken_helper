# Scope and Hygiene Checks ([P4-T4], second pass)

Timestamp: 2026-12-03T02-35
Command: sh SCRATCH/issue-38-scope.sh (git diff --name-status BASE; git status --porcelain; git diff --name-status BASE -- tests/; git diff --name-only BASE -- <never-edited paths>; grep of quicken_helper/ and of the registry module; token counts against git show BASE:<path>; wc -l of touched files), plus Glob of each new test basename across tests/
EXIT_CODE: 0
Output Summary: Re-run after the self-review docstring and comment fix; results unchanged from `scope-check.2026-12-03T02-33.md` except the line counts of the two modified production files. Changed files outside the feature folder and `.claude/agent-memory/` are exactly `quicken_helper/controllers/match_session.py`, `quicken_helper/controllers/category_match_session.py`, `tests/controllers/test_category_match_session.py` (modified) and the untracked `quicken_helper/controllers/cross_reference_registry.py`, `tests/controllers/test_cross_reference_registry.py`, `tests/controllers/test_match_session_registry.py`. Never-edited paths: no diff, no porcelain entry. `_pairs_ix|_auto_pairs_cache|used_excel`: no match. Registry purity Greps: 0 each; imports `__future__` and `collections.abc` only. No suppression or temp-file token count increased. Line counts within bounds. Each new basename matches one path. BASE is `git merge-base origin/main HEAD`.

## Changed Files (AC-13, AC-26)

- Tracked (`git diff --name-status BASE`): feature-folder Markdown under `.dev/active/0038-phase-12-cross-reference-registry/`, the `.dev/potential/` promotion rename, `.claude/agent-memory/` memory files, and `M` for `quicken_helper/controllers/category_match_session.py`, `quicken_helper/controllers/match_session.py`, `tests/controllers/test_category_match_session.py`.
- Untracked (`git status --porcelain`), outside the feature folder and `.claude/agent-memory/`: `quicken_helper/controllers/cross_reference_registry.py`, `tests/controllers/test_cross_reference_registry.py`, `tests/controllers/test_match_session_registry.py`.
- `git diff --name-status BASE -- tests/`: `M tests/controllers/test_category_match_session.py` only.

## Never-Edited Paths (AC-26)

`git diff --name-only BASE --` and `git status --porcelain --` over `quicken_helper/controllers/__init__.py`, `quicken_helper/controllers/data_session.py`, `quicken_helper/gui_viewers/merge_tab.py`, `tests/gui_viewers/test_merge_tab.py`, `quicken_helper/gui_viewers/scaling.py`, `quicken_helper/gui_viewers/app.py`, `quicken_helper/gui_viewers/convert_tab.py`, `pyproject.toml`, `poetry.lock`, `config/file-size-baseline.json`, `.github/`: empty output for both.

## Greps (AC-11, AC-12)

- `grep -rnE "_pairs_ix|_auto_pairs_cache|used_excel" quicken_helper/ --include=*.py`: no match (exit 1).
- `quicken_helper/controllers/cross_reference_registry.py`: `open(` 0, `logging` 0, `tkinter` 0, `pandas` 0; imports `from __future__ import annotations`, `from collections.abc import Hashable, Iterable`.

## Suppression and Temp-File Tokens (AC-25)

Tokens `# noqa`, `# type: ignore`, `# pragma: no cover`, `# pyright:`, `tmp_path`, `tmp_path_factory`, `tempfile`: no count increased in any of the six touched files (`tests/controllers/test_category_match_session.py` keeps its four pre-existing `# type: ignore`; every other count is 0 at BASE and now; new files compared with zero). Added diff lines matching `omit` or `exclude` occur only in feature-folder Markdown prose.

## Logical Line Counts (AC-25, Pre-Mortem `File size`)

| File | Lines | Bound |
|---|---|---|
| quicken_helper/controllers/match_session.py | 464 | <= 800 (below 500) |
| quicken_helper/controllers/category_match_session.py | 207 | <= 800 |
| quicken_helper/controllers/cross_reference_registry.py | 242 | <= 800 |
| tests/controllers/test_category_match_session.py | 469 | < 700 (below 500) |
| tests/controllers/test_cross_reference_registry.py | 486 | < 500 |
| tests/controllers/test_match_session_registry.py | 266 | < 500 |

## New Test Basenames

- `tests/**/test_cross_reference_registry.py`: one match.
- `tests/**/test_match_session_registry.py`: one match.
