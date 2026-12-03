# Pull Request Body

Timestamp: 2026-12-03T14-22
Command: gh pr view 59 --json body
EXIT_CODE: 0
Output Summary: body of pull request 59 as created.

## Suggested title

fix(feature-58): guard transfers in merge apply and close post-epic cleanup follow-ups

## Summary

- Merge apply no longer overwrites transfer transactions. `apply_excel_splits` skips a matched pair whose bank transaction holds a transfer (a category or split-line category in the form `[Account]`) and returns the number of pairs skipped.
- `session.save` reports `transfers_skipped` in its result (integer for the merged QIF target, `null` for the normalized Excel target), and the desktop Merge status line shows the count when it is greater than 0. The sidecar protocol version stays `1.0`.
- Category auto-match no longer pairs an ordinary spreadsheet category with a transfer name such as `[Savings]`. Manual matching to a transfer name is unchanged.
- QIF and CSV follow-ups: the legacy QIF writer keeps digit-only date text, and the CSV profiles fill the Tag (Windows) and Labels (Mac) columns.
- Code and CI follow-ups: `PipelineStep` rejects an unknown role at construction, missing docstrings are added, and three `ci.yml` review notes from issue 24 are applied. The dependency-review job is deferred.

## Why

The GUI modernization epic (issue 44) removed the Tk interface and left a set of small recorded follow-ups. One of them could damage data: `apply_excel_splits` replaces the split list of a matched bank transaction with the Excel splits and clears its top-level category when the Excel group has two or more rows, with no check for transfers. Research confirmed by code read that a matched transfer was written as an ordinary split expense, which turns the transfer into an expense and orphans its other half on import into Quicken. Category auto-match could also map a spreadsheet category such as `Savings` to the transfer name `[Savings]`, which introduces the same damage on a later merge.

## What Changed

### Transfer guard (core)

- New `quicken_helper/controllers/transfer_guard.py` with `is_transfer_category` and `holds_transfer`. A category is a transfer when its stripped text begins with `[` and contains a `]` after at least one character. `[]`, `Food:[x]`, `Savings`, and an empty string are not transfers.
- `apply_excel_splits` in `quicken_helper/controllers/match_excel.py` skips and counts a pair whose Excel side has splits and whose bank transaction holds a transfer, and now returns `int`. Pairs whose Excel side has no splits are not counted, because apply never changed them. Non-transfer pairs are applied as before.
- `CategoryMatchSession.auto_match` passes only non-transfer QIF category names to the fuzzy matcher.

### Sidecar, contract, and desktop

- `quicken_helper/sidecar/context.py` types `apply_excel_splits` as returning `int` and forwards the count; `quicken_helper/sidecar/handlers_session.py` returns `transfers_skipped` in the `session.save` result.
- `contracts/sidecar-protocol/v1/methods/session.save.schema.json` declares `transfers_skipped` (integer or null, minimum 0) in `finished_result`, and the `session.save.finished.json` example includes it.
- The renderer status line appends `Skipped N transfer transactions (left unchanged).` when `transfers_skipped` is a number greater than 0 (`desktop/renderer/merge/rowFormat.ts`).

### QIF, CSV, and code follow-ups

- `quicken_helper/legacy/qif_writer.py` writes digit-only date text unchanged; ISO, `MM/DD/YYYY`, `M/D'YY`, and `date` inputs produce the same output as before.
- `quicken_helper/utilities/csv_profiles.py` fills the Tag and Labels columns from the transaction tag, adds `-> None` annotations, and removes the broad `except Exception`.
- `PipelineStep` in `quicken_helper/controllers/pipeline.py` raises `ValueError` naming an unknown role.
- Google-style docstrings are added to `ConversionRequest.__post_init__`, the nested functions in `quicken_helper/controllers/conversion_pipeline.py`, and the nested `write_merged` and `write_normalized` in `quicken_helper/sidecar/handlers_session.py`.

### CI and docs

- `.github/workflows/ci.yml` and `docs/developer-tooling.md`: revised cancellation wording (a superseded pull-request run is cancelled), the `Enforce Python coverage thresholds` step reads only the `## Coverage Thresholds` section of `CLAUDE.md` and fails with a message when the heading is missing, and `Verify poetry.lock is in sync` runs after `Cache virtualenv` and before `Install dependencies` in `static-checks`.
- Feature documents and evidence under `.dev/active/0058-post-epic-cleanup/` (research, spec, user story, plan, evidence).

### Tests

- New: `test_match_excel_transfers.py`, `test_transfer_guard.py`, `test_category_match_session_transfers.py`, `test_pipeline_step.py`, `test_sidecar_save_transfers.py`, `test_qif_writer_dates_tags.py`, `TransactionMatchView.transfers.test.tsx`.
- Updated: `test_csv_profiles.py`, `rowFormat.test.ts`, `protocol-v1.contract.test.ts`, and the sidecar test doubles and handler tests.

## Architecture / How It Fits Together

`transfer_guard` is a pure module in `controllers` that imports only `quicken_helper.data_model.interfaces`. Both `match_excel.apply_excel_splits` and `CategoryMatchSession.auto_match` use it. The sidecar `session.save` handler for the merged QIF target calls `apply_excel_splits` through `SidecarServices`, places the returned count in `transfers_skipped`, and the renderer formats it into the Merge status line. A skipped transfer stays in the matched-only export and is written unchanged through `legacy_write`.

## Verification

Completed (local, from the recorded evidence under `.dev/active/0058-post-epic-cleanup/evidence/`):

- Regression first: the transfer-overwrite test failed before the guard was implemented; the failing run is in `evidence/regression-testing/transfer-overwrite-fail-before.2026-12-03T13-52.md`.
- Python: 1375 pytest tests pass, with 99.34% line and 97.62% branch coverage.
- TypeScript: 590 Jest tests pass, with 100% coverage.
- Black, Ruff, Pyright, `format:check`, `lint`, `typecheck`, `lint:arch`, and actionlint are clean.
- Per-phase gates P1 to P4 and the per-file coverage comparison against the Phase 0 baseline pass.

Pending on this pull request's CI run: AC19 (every action reference pinned to a commit SHA and `Workflow lint` passing), AC20 (every `CI` check including `CI Required Gate`), and AC26 (`quality-checks7 / Code Quality & Tests (3.13)` including `Enforce Python coverage thresholds`). CI results are not available at the time of writing.

Recommended:

```text
poetry run black --check .
poetry run ruff check --no-fix
poetry run pyright
sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov --cov-branch --cov-report=term-missing
npm run format:check && npm run lint && npm run typecheck && npm run lint:arch
sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage
```

## Backward Compatibility / Migration Notes

- `apply_excel_splits` now returns `int` instead of `None`. In-repo callers (`quicken_helper/sidecar/context.py` and the sidecar test doubles) are updated.
- `transfers_skipped` is an additive field of the `session.save` `finished_result`. The protocol version stays `1.0` (spec decision D4); `quicken_helper/sidecar/__init__.py` and `desktop/shared/protocol/v1-methods.ts` are unchanged.
- Merge output for non-transfer transactions is unchanged. Transfer pairs with Excel splits are now left as the bank file has them, where they were previously overwritten.
- `PipelineStep` now raises `ValueError` for an unknown role at construction instead of failing later.

## Risks and Mitigations

- A transfer is detected by bracket syntax only. Mitigation: the rule is covered by parametrized tests for `[Savings]`, ` [Savings] `, `[Savings]/Class`, `[]`, `Food:[x]`, and an empty string.
- A consumer that requires the exact `session.save` result shape could see the new field. Mitigation: the field is additive and schema-validated in Python and TypeScript contract tests.
- Rollback: revert this pull request; no data migration is involved.

## Review Guide

1. `quicken_helper/controllers/transfer_guard.py` and `quicken_helper/controllers/match_excel.py`, with `tests/controllers/test_match_excel_transfers.py`.
2. `quicken_helper/controllers/category_match_session.py`.
3. Sidecar and contract: `quicken_helper/sidecar/context.py`, `quicken_helper/sidecar/handlers_session.py`, `contracts/sidecar-protocol/v1/`, `desktop/renderer/merge/rowFormat.ts`.
4. QIF, CSV, and pipeline follow-ups: `quicken_helper/legacy/qif_writer.py`, `quicken_helper/utilities/csv_profiles.py`, `quicken_helper/controllers/pipeline.py`, `quicken_helper/controllers/conversion_pipeline.py`.
5. `.github/workflows/ci.yml` and `docs/developer-tooling.md`.
6. The `.dev/active/0058-post-epic-cleanup/` documents and evidence are bulk additions and can be skimmed.

## Follow-ups

- Dependency-review job: deferred. `gh api repos/{owner}/{repo}/dependency-graph/sbom` returned HTTP 404, so the job is not added; it requires the dependency graph to be enabled first (`evidence/other/dependency-review-precheck.2026-12-03T14-10.md`).
- Dropped: `L--Split--` emission, because `QTransaction.emit_category` is reached only through the model emitter that no production writer calls.
- Deferred with reasons in `evidence/other/follow-ups.2026-12-03T14-13.md`: shared test reporter double, `dispatcher.py` docstrings, `TaskManager._start` registration leak, ESLint `import/no-unresolved` setting, `ConvertView` rejection branch, `app.test.tsx` listener-count assertion, merge list export and task resolution after a sidecar restart, design follow-ups of issues 36, 40, and 42, the whole-file threshold reader in `jest.config.cjs`, the stale check list in `CLAUDE.md`, and the legacy duplicate CSV writers in `quicken_helper/legacy/qif_writer.py`.

## GitHub Auto-close

- Closes #58

🤖 Generated with [Claude Code](https://claude.com/claude-code)
