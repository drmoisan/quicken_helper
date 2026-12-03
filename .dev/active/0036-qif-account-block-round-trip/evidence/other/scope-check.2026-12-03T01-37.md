# Scope and Hygiene Check (Issue #36, [P4-T4])

Timestamp: 2026-12-03T01-37
Command: sh SCRATCH/issue-36-scope.sh (git diff --name-status BASE; git status --porcelain; git diff --name-only BASE -- <never-edited and unmodified paths>; token counts against git show BASE:<path>; wc -l; tracked-or-untracked basename count) plus a Glob of each new test basename across `tests/`
EXIT_CODE: 0
Output Summary: Changed code and test files outside `FEATURE` and `.claude/agent-memory/` are exactly the three production files, the two created test files, and the four edited test files. The never-edited path diff is empty. No suppression or temporary-file token count increased. `pyproject.toml` and `poetry.lock` are unchanged. Every touched file is within its size limit, and each new basename matches one path.

`BASE` = `git merge-base origin/main HEAD`.

## Changed paths outside `FEATURE` and `.claude/agent-memory/`

| Status | Path | Class |
|---|---|---|
| M | `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | production |
| M | `quicken_helper/data_model/q_wrapper/q_transaction.py` | production |
| M | `quicken_helper/legacy/qif_writer.py` | production |
| ?? (new) | `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py` | created test ([P1-T2]) |
| ?? (new) | `tests/legacy/test_qif_writer_dates_tags.py` | created test ([P3-T1]) |
| M | `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py` | edited test ([P1-T1]) |
| M | `tests/data_model/q_wrapper/test_qif_transaction_regressions.py` | edited test ([P2-T1], [P2-T3]) |
| M | `tests/data_model/q_wrapper/test_qif_transaction_ordering.py` | edited test ([P2-T2]) |
| M | `tests/legacy/test_qif_to_csv_unit.py` | edited test ([P3-T2]) |

The `BASE` diff also lists `R077 .dev/potential/2026-12-03-qif-account-block-round-trip.md -> .dev/potential/promoted/2026-12-03-qif-account-block-round-trip.md`. That rename is the feature-promotion record, committed on the branch by the orchestrator before execution began (documentation commit, not part of this execution). It is neither a code nor a test file. This execution did not touch it.

## Never-edited and unmodified paths

`git diff --name-only BASE --` over `tests/gui_viewers/test_merge_tab.py`, `quicken_helper/gui_viewers/merge_tab.py`, `quicken_helper/gui_viewers/scaling.py`, `quicken_helper/gui_viewers/app.py`, `quicken_helper/gui_viewers/convert_tab.py`, `quicken_helper/data_model/q_wrapper/q_account.py`, `tests/data_model/q_wrapper/test_qif_account.py`, `pyproject.toml`, `poetry.lock`, `.github`, and the unmodified test files named in [P1-T3] and [P3-T3] (`test_qif_file_parser_emitter_sections.py`, `test_qif_file_parser_emitter_edges.py`, `tests/controllers/test_qif_loader_protocol.py`, `tests/legacy/test_qif_writer.py`, `tests/legacy/test_qif_writer_extra.py`, `tests/legacy/test_qif_writer_legacy_write.py`, `tests/legacy/test_qif_writer_filters.py`, `tests/data_model/q_wrapper/test_qif_transaction_to_dict.py`): no output (empty list). `git status --porcelain` lists none of them.

## Token counts (BASE -> now) and logical lines

| File | `# noqa` | `# type: ignore` | `# pragma: no cover` | `# pyright:` | `tmp_path` | `tempfile` | `mkdir` | Lines |
|---|---|---|---|---|---|---|---|---|
| `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 634 |
| `quicken_helper/data_model/q_wrapper/q_transaction.py` | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 334 |
| `quicken_helper/legacy/qif_writer.py` | 0->0 | 1->1 | 0->0 | 0->0 | 0->0 | 0->0 | 1->1 | 631 |
| `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py` | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 203 |
| `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_account_blocks.py` (new) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 298 |
| `tests/data_model/q_wrapper/test_qif_transaction_regressions.py` | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 130 |
| `tests/data_model/q_wrapper/test_qif_transaction_ordering.py` | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 0->0 | 270 |
| `tests/legacy/test_qif_writer_dates_tags.py` (new) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 162 |
| `tests/legacy/test_qif_to_csv_unit.py` | 0->0 | 12->12 | 0->0 | 0->0 | 0->0 | 0->0 | 7->7 | 412 |

The pre-existing `# type: ignore` and `mkdir` occurrences in `qif_writer.py` and `test_qif_to_csv_unit.py` are unchanged in count and are not part of this change. Line counts are `wc -l`; every file ends with a newline, so the count equals the logical line count. All production files are at or below 800 (and 700), and both new test files are below 500.

## New test basenames

- `test_qif_file_parser_emitter_account_blocks.py`: Glob `tests/**/test_qif_file_parser_emitter_account_blocks.py` matches one path.
- `test_qif_writer_dates_tags.py`: Glob `tests/**/test_qif_writer_dates_tags.py` matches one path.

## Dependency and coverage configuration

`pyproject.toml` and `poetry.lock` do not appear in the `BASE` diff or in `git status --porcelain`, so no dependency and no coverage `omit` or `exclude` entry was added.
