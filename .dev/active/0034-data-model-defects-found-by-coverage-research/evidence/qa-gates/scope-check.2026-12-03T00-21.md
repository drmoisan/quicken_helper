# Scope and Hygiene Check ([P5-T4])

Timestamp: 2026-12-03T00-21
Command: git diff --name-status BASE; git status --porcelain; sh SCRATCH/issue-34-scope.sh (never-edited BASE diff and status, Grep under tests/, NotImplementedError Grep, suppression and temp-file token counts against `git show BASE:<path>`, logical line counts, new-basename search)
EXIT_CODE: 0
Output Summary: every acceptance condition of [P5-T4] holds. Changed files outside FEATURE and `.claude/agent-memory/` are the eight production files, the staged deletion of `quicken_helper/gui_viewers/utils.py`, and the test files of Phases 1 to 4. The never-edited paths show no BASE diff and no working-tree status. No suppression or temp-file token count increases. Every touched file is at or below 800 lines, and new files are below 500. Each new basename matches one path.

BASE = 3d3db3fe44ab4528d6b00013d88723149f6d2a79.

## Changed files outside FEATURE and `.claude/agent-memory/`

| Status | Path | Origin |
|---|---|---|
| M | quicken_helper/controllers/match_excel.py | F4 ([P3-T2]) |
| M | quicken_helper/data_model/excel/excel_transaction.py | F5 ([P3-T4]) |
| M | quicken_helper/data_model/q_wrapper/q_account.py | F2 ([P1-T8]) |
| M | quicken_helper/data_model/q_wrapper/q_transaction.py | F1, N1, N2, F2 ([P1-T2], [P1-T4], [P1-T6], [P1-T7]) |
| M | quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py | F3 ([P2-T2]) |
| M | quicken_helper/gui_viewers/category_popout.py | D2 ([P4-T4]) |
| M | quicken_helper/gui_viewers/helpers.py | F8 ([P4-T1]) |
| M | quicken_helper/utilities/core_util.py | F6, F7 ([P3-T6]) |
| D (staged) | quicken_helper/gui_viewers/utils.py | D1 ([P4-T3]) |
| M | tests/controllers/test_io_service_errors.py | docstring ([P1-T7]) |
| M | tests/controllers/test_match_excel_workflows.py | N2, F4 ([P1-T5], [P3-T1], [P3-T2]) |
| M | tests/data_model/excel/test_excel_transaction.py | F5 ([P3-T3], [P3-T4]) |
| M | tests/data_model/q_wrapper/test_qif_file_emit_fallbacks.py | docstring ([P1-T7]) |
| M | tests/data_model/q_wrapper/test_qif_transaction.py | N1 ([P1-T4]) |
| M | tests/data_model/q_wrapper/test_qif_transaction_ordering.py | F1, F2 ([P1-T2], [P1-T7]) |
| M | tests/data_model/q_wrapper/test_qif_value_object_ordering.py | F2 ([P1-T8]) |
| M | tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py | docstring ([P2-T2]) |
| M | tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py | F3 ([P2-T1], [P2-T2]) |
| M | tests/gui_viewers/test_app.py | F11 ([P4-T2]) |
| M | tests/gui_viewers/test_category_popout.py | D2 ([P4-T4]) |
| M | tests/gui_viewers/test_helpers.py | F8 ([P4-T1]) |
| M | tests/utilities/test_core_util_convert_value.py | F6 ([P3-T5], [P3-T6]) |
| ?? | tests/data_model/q_wrapper/test_qif_transaction_regressions.py | new ([P1-T1], [P1-T3], [P1-T5]) |
| ?? | tests/data_model/q_wrapper/test_qif_transaction_to_dict.py | new ([P1-T6]) |

The committed BASE diff also shows `R094 .dev/potential/2026-12-02-data-model-defects-found-by-coverage-research.md -> .dev/potential/promoted/...`. This is the promotion record committed before execution, in commit 3ee6922, and is not an executor change.

## Never-edited paths

`git diff --name-only BASE --` and `git status --porcelain --` over tests/gui_viewers/test_merge_tab.py, quicken_helper/gui_viewers/scaling.py, app.py, convert_tab.py, merge_tab.py, quicken_helper/legacy/qif_writer.py, quicken_helper/controllers/io_service.py, quicken_helper/gui_viewers/csv_profiles.py, quicken_helper/data_model/q_wrapper/q_file.py, config/file-size-baseline.json, pyproject.toml, poetry.lock, and .github: both list nothing.

## Grep results

| Search | Scope | Matches |
|---|---|---|
| `known defect` | tests/ | 0 |
| `_MISSING_SPLITS` | tests/ | 0 |
| `emit_qif_transactions` | tests/ | 2, both in `test_emit_qif_transactions_is_removed` (definition and `hasattr` lines) |
| `NotImplementedError` | quicken_helper/data_model/q_wrapper/q_account.py | 0 |
| `NotImplementedError` | tests/data_model/q_wrapper/test_qif_transaction_ordering.py | 0 |
| `NotImplementedError` | tests/data_model/q_wrapper/test_qif_value_object_ordering.py | 0 |

## Token counts (BASE -> now)

For every changed file, the counts of `# noqa`, `# type: ignore`, `# pragma: no cover`, `# pyright:`, `tmp_path`, `tempfile`, and `mkdir` are unchanged or lower. The non-zero counts are:

- quicken_helper/controllers/match_excel.py: `# type: ignore` 1 -> 1.
- quicken_helper/gui_viewers/category_popout.py: `# pragma: no cover` 1 -> 0.
- quicken_helper/gui_viewers/helpers.py: `# type: ignore` 1 -> 1.
- quicken_helper/utilities/core_util.py: `# type: ignore` 3 -> 3.
- tests/data_model/q_wrapper/test_qif_transaction.py: `# type: ignore` 1 -> 1.
- tests/gui_viewers/test_app.py: `# type: ignore` 18 -> 18.
- tests/gui_viewers/test_category_popout.py: `# type: ignore` 9 -> 9.

The two new test files hold none of these tokens. No count increases.

## Logical line counts (BASE -> now)

| File | BASE | Now |
|---|---|---|
| quicken_helper/controllers/match_excel.py | 544 | 511 |
| quicken_helper/data_model/excel/excel_transaction.py | 284 | 290 |
| quicken_helper/data_model/q_wrapper/q_account.py | 73 | 93 |
| quicken_helper/data_model/q_wrapper/q_transaction.py | 269 | 339 |
| quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py | 584 | 585 |
| quicken_helper/gui_viewers/category_popout.py | 116 | 109 |
| quicken_helper/gui_viewers/helpers.py | 319 | 330 |
| quicken_helper/utilities/core_util.py | 439 | 414 |
| tests/controllers/test_io_service_errors.py | 119 | 119 |
| tests/controllers/test_match_excel_workflows.py | 323 | 291 |
| tests/data_model/excel/test_excel_transaction.py | 220 | 236 |
| tests/data_model/q_wrapper/test_qif_file_emit_fallbacks.py | 426 | 426 |
| tests/data_model/q_wrapper/test_qif_transaction.py | 204 | 203 |
| tests/data_model/q_wrapper/test_qif_transaction_ordering.py | 265 | 270 |
| tests/data_model/q_wrapper/test_qif_value_object_ordering.py | 207 | 238 |
| tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_edges.py | 167 | 168 |
| tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py | 158 | 202 |
| tests/gui_viewers/test_app.py | 293 | 300 |
| tests/gui_viewers/test_category_popout.py | 223 | 211 |
| tests/gui_viewers/test_helpers.py | 362 | 413 |
| tests/utilities/test_core_util_convert_value.py | 277 | 299 |
| tests/data_model/q_wrapper/test_qif_transaction_regressions.py | new | 117 |
| tests/data_model/q_wrapper/test_qif_transaction_to_dict.py | new | 209 |

Every file is at or below 800 lines, and every file that started below 500 is still below 500. `match_excel.py` started at 544 and shrank to 511. `qif_file_parser_emitter.py` started at 584 and grew by one line, to 585.

## New basenames

| Basename | Paths under tests/ |
|---|---|
| test_qif_transaction_regressions.py | 1 |
| test_qif_transaction_to_dict.py | 1 |
