# Scope Check

Timestamp: 2026-12-03T14-13
Command: sh SCRATCH/issue-58-scope.sh (git diff --name-status BASE; git status --porcelain; git diff --stat BASE -- <never-edited files>; line counts; duplicate-basename check; determinism Grep)
EXIT_CODE: 0
Output Summary: Changed paths outside FEATURE and `.claude/agent-memory/` are limited to the files named in [P1-T1] to [P4-T4]; the never-edited diff is empty; every counted file is at most 800 logical lines; no duplicate test basename; the determinism Grep has no match (AC12, AC16, AC22, AC23, AC24).

## Changed paths outside FEATURE and `.claude/agent-memory/`

Modified: `.github/workflows/ci.yml`, `docs/developer-tooling.md`, `contracts/sidecar-protocol/v1/examples/session.save.finished.json`, `contracts/sidecar-protocol/v1/methods/session.save.schema.json`, `desktop/renderer/merge/rowFormat.ts`, `quicken_helper/controllers/category_match_session.py`, `quicken_helper/controllers/conversion_pipeline.py`, `quicken_helper/controllers/match_excel.py`, `quicken_helper/controllers/pipeline.py`, `quicken_helper/legacy/qif_writer.py`, `quicken_helper/sidecar/context.py`, `quicken_helper/sidecar/handlers_session.py`, `quicken_helper/utilities/csv_profiles.py`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/renderer/merge/rowFormat.test.ts`, `tests/legacy/test_qif_writer_dates_tags.py`, `tests/sidecar/sidecar_harness.py`, `tests/sidecar/test_sidecar_context.py`, `tests/sidecar/test_sidecar_contract.py`, `tests/sidecar/test_sidecar_handlers_session.py`, `tests/utilities/test_csv_profiles.py`.

Added (untracked): `quicken_helper/controllers/transfer_guard.py`, `tests/controllers/test_transfer_guard.py`, `tests/controllers/test_match_excel_transfers.py`, `tests/controllers/test_category_match_session_transfers.py`, `tests/controllers/test_pipeline_step.py`, `tests/sidecar/test_sidecar_save_transfers.py`, `tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx`.

Other paths in the listing, not changed by this execution:

- `.dev/potential/promoted/2026-12-03-post-epic-cleanup.md`: committed in `18f27a3` before execution (planning artifact).
- `.dev/epics/gui-modernization/epic-status.md`: pre-existing untracked file, left alone as instructed.

## Never-edited files

`git diff --stat BASE --` over `CLAUDE.md`, `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `quicken_helper/data_model/q_wrapper/q_transaction.py`, `quicken_helper/sidecar/payloads.py`, `quicken_helper/sidecar/__init__.py`, `desktop/shared/protocol/v1-methods.ts`, `desktop/renderer/merge/TransactionMatchView.tsx`, `jest.config.cjs`, `pyproject.toml`, `config/file-size-baseline.json`: empty (0 lines).

`git diff -U0 BASE -- quicken_helper/legacy/qif_writer.py` hunks are inside `_qif_date_text` only (lines 495 to 513); the legacy CSV writers are unchanged.

## Line counts (`wc -l`; logical lines are at most one more)

| File | Lines |
|---|---|
| .github/workflows/ci.yml | 356 |
| contracts/sidecar-protocol/v1/examples/session.save.finished.json | 14 |
| contracts/sidecar-protocol/v1/methods/session.save.schema.json | 116 |
| desktop/renderer/merge/rowFormat.ts | 231 |
| quicken_helper/controllers/category_match_session.py | 215 |
| quicken_helper/controllers/conversion_pipeline.py | 414 |
| quicken_helper/controllers/match_excel.py | 576 |
| quicken_helper/controllers/pipeline.py | 514 (cap 520 from [P3-T3]) |
| quicken_helper/legacy/qif_writer.py | 641 |
| quicken_helper/sidecar/context.py | 283 |
| quicken_helper/sidecar/handlers_session.py | 288 |
| quicken_helper/utilities/csv_profiles.py | 118 |
| quicken_helper/controllers/transfer_guard.py | 48 |
| tests/desktop/contracts/protocol-v1.contract.test.ts | 406 |
| tests/desktop/renderer/merge/rowFormat.test.ts | 346 |
| tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx | 79 |
| tests/legacy/test_qif_writer_dates_tags.py | 186 |
| tests/sidecar/sidecar_harness.py | 493 |
| tests/sidecar/test_sidecar_context.py | 251 |
| tests/sidecar/test_sidecar_contract.py | 394 |
| tests/sidecar/test_sidecar_handlers_session.py | 491 |
| tests/sidecar/test_sidecar_save_transfers.py | 188 |
| tests/utilities/test_csv_profiles.py | 138 |
| tests/controllers/test_category_match_session_transfers.py | 86 |
| tests/controllers/test_match_excel_transfers.py | 241 |
| tests/controllers/test_pipeline_step.py | 73 |
| tests/controllers/test_transfer_guard.py | 113 |

Every file is at most 800 lines; `config/file-size-baseline.json` is unchanged. Markdown files are exempt and not counted.

## Duplicate test basenames

`find tests -name "test_*.py"` basenames sorted with `uniq -d`: 0 duplicates.

## Determinism Grep

Pattern `tmp_path|tmpdir|tempfile|time\.sleep|setTimeout|requests|urllib|socket`:
- New test files (whole content, all lines added): 0 matches.
- Added lines of changed tracked test files (`git diff BASE -- tests`): 0 matches.
