# Research: post-epic-cleanup (Issue #58)

- Issue: #58
- Branch: `feature/post-epic-cleanup-58` (from `main` at `a5ae25e`)
- Research file stamp: supplied by the orchestrator (`2026-12-03T13-35`); the task-researcher has no clock tool, so the orchestrator confirms or renames the stamp.
- Scope of reading: the files cited below, read with the Read and Grep tools at the stated paths. No test suite was run. Facts that need `git` or `gh` are marked for the orchestrator.

## 1. Summary of Findings

| # | Candidate | Still applies after the epic | Recommendation |
|---|---|---|---|
| 1 | Transfer guard on merge apply | Yes. Reproducible: a matched bank transfer loses its `[Account]` category when the Excel group has two or more rows. | Do now. |
| 1b | Category auto-match pairing a bracketed QIF name | Yes. Default fuzzy threshold pairs `Savings` with `[Savings]` (ratio 0.875 >= 0.84). | Do now (2-line guard). |
| 2a | `L--Split--` in place of the category | Only in the model emitter `QTransaction.emit_category`, which no production writer calls. | Drop (moot for production output). |
| 2b | `_qif_date_text` reads digit-only text as a serial | Yes, on the production QIF write path. | Do now. |
| 2c | Empty CSV Tag / Labels columns | Yes, in `quicken_helper/utilities/csv_profiles.py` (the production CSV writer). | Do now. |
| 3a | Shared test reporter double | Yes (eight copies). | Defer. |
| 3b | `PipelineStep.role` run-time validation | Yes. | Do now. |
| 3c | Short docstrings in `conversion_pipeline.py` | Yes. | Do now. |
| 4 | Three `ci.yml` notes from issue #24 | All three still apply to the current text. | Do now. |
| 5 | Dependency-review job | Applies; precondition (dependency graph) not verified. | Do now, conditional on one `gh api` precheck. |

Recommended production-file count: 10 code files (9 Python, 1 TypeScript), plus 2 protocol contract JSON files, 1 workflow file, and 1 documentation file. Detail in section 8.

## 2. Candidate 1 — Transfer Guard

### 2.1 Current behavior (verified by code read)

The only path that copies matched spreadsheet values onto a QIF transaction is `apply_excel_splits`:

- `quicken_helper/controllers/match_excel.py` lines 519-553. For each `(bank_txn, excel_txn)` in `session.pairs`: when the Excel side has no splits it `continue`s (lines 543-545); otherwise it assigns `bank_txn.splits = list(excel_splits)` (lines 548-550) and, when `clear_top_category` is true, sets `bank_txn.category = ""` (lines 552-553). There is no check of the bank category or of the bank's existing split categories.
- `quicken_helper/sidecar/context.py` lines 111-113: `default_apply_excel_splits` calls it with `clear_top_category=True`. `SidecarServices.apply_excel_splits` is typed `Callable[[MatchSession], None]` (line 185).
- `quicken_helper/sidecar/handlers_session.py` lines 172-193: `session.save` with target `merged_qif` calls `services.apply_excel_splits(match)`, selects rows, writes QIF, and returns `{"target", "output_path", "transactions_written"}`.
- When the Excel side has splits: `map_group_to_excel_txn` in `quicken_helper/data_model/excel/excel_transaction.py` lines 158-180 builds splits only for a group of two or more rows; a single-row group has no splits (lines 177-178), so apply leaves that bank transaction untouched (confirmed by `tests/controllers/test_match_excel_workflows.py` lines 265-282).
- The written QIF comes from `legacy_write` in `quicken_helper/legacy/qif_writer.py` lines 533-627 via `to_dict`; with category `""` and splits present it writes no `L` line and one `S` line per Excel split (lines 573-575, 615-626).

Consequence: a matched bank transaction with category `[Savings]` and a multi-row Excel group is written as an ordinary split expense, and the transfer link is lost. An existing bank split line whose category is `[Savings]` is also discarded, because the whole split list is replaced. No other controller writes matched values onto bank transactions: `match_session.py` holds only pairing state, `match_helpers.py` lines 35-66 only read records, `data_session.py` loads, and `handlers_match.py` only pairs and lists. No transfer detection exists in `quicken_helper/` (Grep for `transfer`, `startswith("["`: only investment `transfer_amount` hits).

### 2.2 Category-matching flow

- `CategoryMatchSession` (`quicken_helper/controllers/category_match_session.py`) never renames QIF data. `apply_to_excel` (lines 143-204) rewrites only the workbook's `Canonical MECE Category` column through the mapping.
- `extract_qif_categories` (`match_excel.py` lines 339-366) collects transaction and split categories, so bracketed transfer names are QIF candidates.
- `CategoryMatchSession.auto_match` (lines 82-98) links every pair from `fuzzy_autopairs` (`match_excel.py` lines 421-452, default threshold 0.84). `SequenceMatcher` on lower-cased text gives `savings` vs `[savings]` = 2*7/(7+9) = 0.875, so the default auto-match maps an Excel `Savings` category to QIF `[Savings]`. Saving the normalized workbook then writes `[Savings]` into the spreadsheet, and a later merge of that workbook creates transfer split lines from expense rows. `manual_match` (lines 100-119) can also map to a bracketed name; that is an explicit user choice and stays allowed.

### 2.3 Recommended design

- New module `quicken_helper/controllers/transfer_guard.py` with two pure functions:
  - `is_transfer_category(category: str) -> bool`: true when the stripped text starts with `[` and contains a closing `]` after at least one character (QIF transfer form `[Account]`, optionally followed by `/class`). Tags are already separated from `category` by the parser and by `to_dict`, so no `/` handling is needed beyond not requiring `]` at the end.
  - `holds_transfer(txn: ITransaction) -> bool`: true when the transaction category or any existing split category is a transfer.
- Guard in one place, `apply_excel_splits`: after the existing "no Excel splits" `continue`, skip the pair when `holds_transfer(bank_txn)`, leaving it unchanged, and count it. Change the return type from `None` to `int` (the number of skipped transfer transactions). Skipping is per transaction, not per split line, because the function replaces the whole split list; a per-line merge would need amount reconciliation that the feature does not define. Pairs whose Excel side has no splits are not counted, because apply never changed them.
- `CategoryMatchSession.auto_match`: pass `fuzzy_autopairs` the QIF names that are not transfers. `manual_match`, `unmatched`, and listings stay unchanged.
- Sidecar: `SidecarServices.apply_excel_splits: Callable[[MatchSession], int]`; `default_apply_excel_splits` returns the count; `write_merged` adds `"transfers_skipped": <int>`; `write_normalized` adds `"transfers_skipped": None` (mirrors `transactions_written`).
- Desktop: `saveStatusLine` in `desktop/renderer/merge/rowFormat.ts` lines 207-214 appends `Skipped N transfer transactions (left unchanged).` when `transfers_skipped` is a number above 0. `TaskResult` is an untyped record (line 26), so `desktop/shared/protocol/v1-methods.ts` needs no change; `session.save` there types only `params` and `TaskRef` (lines 177-185).

### 2.4 Protocol contract

- `contracts/sidecar-protocol/v1/methods/session.save.schema.json` `finished_result` (lines 61-87) has `additionalProperties: false`, so the new key must be added: property `transfers_skipped` with `"type": ["integer", "null"], "minimum": 0`, and added to `required` (both handler branches always emit it).
- `contracts/sidecar-protocol/v1/examples/session.save.finished.json` gains `"transfers_skipped": 0`. Both the Python contract test (`tests/sidecar/test_sidecar_contract.py`) and the TypeScript contract test (`tests/desktop/contracts/protocol-v1.contract.test.ts`, Ajv 2020 over the examples) validate against these files.
- Version: no change. Spec SD3 (`.dev/active/0047-desktop-python-sidecar/spec.md` line 149) and epic decision D3 (`.dev/epics/gui-modernization/epic.md` line 92) refuse only a major mismatch and accept any minor; neither defines a minor-bump rule. The change adds a result key, removes nothing, and the sidecar and renderer ship in one package. Keeping `PROTOCOL_VERSION = "1.0"` (`quicken_helper/sidecar/__init__.py` line 28; `desktop/shared/protocol/v1-methods.ts` line 7) also keeps the packaging smoke step (`ci.yml` lines 303-309, requires `1.0`) unchanged. The plan records this decision in the spec.
- `quicken_helper/sidecar/payloads.py` builds no save result (Grep: no `transactions_written`), so it is not touched.

### 2.5 Tests

- New `tests/controllers/test_transfer_guard.py`: parametrized truth table for `is_transfer_category` (`[Savings]`, ` [Savings] `, `[Savings]/Class`, `[]`, `Savings`, `Food:[x]`, `""`), and `holds_transfer` for transaction category, split category, and neither. A `hypothesis` property is optional.
- Fail-before test in a new `tests/controllers/test_match_excel_transfers.py` (keeps `test_match_excel_workflows.py`, 291 lines, unchanged): a bank `[Savings]` transaction matched to a two-split Excel transaction keeps its category and splits after apply, and the return value is 1; the same for a bank split line `[Savings]`; a non-transfer pair in the same session is changed exactly as before (output unchanged for non-transfers); a transfer paired with a no-split Excel side is not counted.
- Category: new `tests/controllers/test_category_match_session_transfers.py` (the existing file has 469 lines): auto-match does not pair `Savings` with `[Savings]`; manual match to `[Savings]` still succeeds.
- Sidecar: update `test_save_merged_qif_writes_through_services` and `test_save_normalized_excel_writes_through_services` (`tests/sidecar/test_sidecar_handlers_session.py` lines 245-305) for the new key; make `SaveRecorder.apply_splits` (`tests/sidecar/sidecar_harness.py` lines 422-424) return a configurable count; change `apply_excel_splits=lambda session: None` (`tests/sidecar/test_sidecar_contract.py` line 242) to return `0` (Pyright strict fails otherwise); check `tests/sidecar/test_sidecar_context.py` lines 110-118 (`default_apply_excel_splits` recorder) for the return value. Put a new non-zero-count test in a new file `tests/sidecar/test_sidecar_save_transfers.py`, because `test_sidecar_handlers_session.py` has 489 lines and `sidecar_harness.py` 486.
- TypeScript: `tests/desktop/renderer/merge/rowFormat.test.ts` (310 lines): status line with `transfers_skipped` 0, 2, absent, and non-number.

## 3. Candidate 2 — QIF Follow-ups (issue #36)

Sources: `.dev/active/0036-qif-account-block-round-trip/evidence/other/follow-ups.2026-12-03T01-38.md` item 10 and items 2-3; `review-follow-ups.2026-12-03T01-51.md` bullet 1.

- 2a `L--Split--`: `QTransaction.emit_category` (`quicken_helper/data_model/q_wrapper/q_transaction.py` lines 169-179) writes `--Split--` when splits exist. Its only callers are `QTransaction.emit_qif` (line 234) and, through `QuickenFile.emit_qif` (`q_file.py` lines 158-160), `QifFileParserEmitter.emit` (`qif_file_parser_emitter.py` line 99-100). No production write path calls these: merged and converted QIF go through `io_service.write_qif` to `legacy_write`, which writes the real category (`qif_writer.py` line 573-575). `--Split--` is also the form Quicken itself uses for split transactions. Recommendation: drop, reason "no production writer emits it; the model emitter matches Quicken's own split form". This item touches neither `qif_file_parser_emitter.py` nor `q_transaction.py`.
- 2b `_qif_date_text` (`quicken_helper/legacy/qif_writer.py` lines 489-509), called by `legacy_write` line 563: `to_date(value, False)` reads digit-only text as a spreadsheet serial (`"2"` becomes `01/02/1900`; `"99999999"` raises `OverflowError`, per the #36 review). Smallest change: when `value` is a `str` whose stripped text is all digits, return `str(value)` unchanged before calling `to_date`. Tests: in `tests/legacy/test_qif_writer_dates_tags.py` (162 lines), `"2"` and `"99999999"` are written unchanged, and ISO, `MM/DD/YYYY`, `M/D'YY`, and `date` inputs are unchanged. Search `tests/legacy/` for an assertion of the serial behavior first (Grep for `_qif_date_text|1900|serial` found none).
- 2c CSV Tag / Labels: the production CSV writers are `write_csv_quicken_windows` and `write_csv_quicken_mac` in `quicken_helper/utilities/csv_profiles.py` (lines 33-79), reached through `io_service.write_csv` (`quicken_helper/controllers/io_service.py` lines 116-153) and `conversion_pipeline.write_conversion_output` (lines 237-244). The Tag column (line 48) and the Labels column (line 76) are written as `""`. `QTransaction.to_dict` emits `tag` when non-empty (`q_transaction.py` lines 284-291). Smallest change: write `t.get("tag", "")` in both columns. The same file can take the #50 review note (`.dev/active/0050-desktop-packaging-tk-retirement/code-review.2026-12-03T12-54.md` line 46): annotate both functions `-> None` and narrow `except Exception` (line 63) to `ValueError`. The duplicate writers in `quicken_helper/legacy/qif_writer.py` lines 305-384 have no production caller (Grep); leave them unchanged and record them as dead-code follow-up. Tests: existing `tests/utilities/test_csv_profiles.py` records carry no `tag`, so its two assertions stay valid; add one tagged record per profile.
- File size: `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` is 697 logical lines (Grep count of line terminators: 697), 3 below the advisory tier of 700 and 103 below the hard limit. No recommended change touches it. `config/file-size-baseline.json` lists no file. `qif_writer.py` is 631 lines and grows by about 4.

## 4. Candidate 3 — Review Follow-ups (issues 40, 42, epic children 45-50)

Read: follow-ups of #40 (`follow-ups.2026-12-03T03-47.md`), #42 (`follow-ups.2026-12-03T05-39.md`), #49 (`follow-ups.2026-12-03T11-24.md`); the findings tables of the latest `code-review.*.md` of #40, #42, #45, #46, #47, #48, #49, #50; the latest feature audits of #47, #49, and #50 (no PARTIAL or FAIL criteria).

| Source | Follow-up | Assessment |
|---|---|---|
| #42 review, Minor | Docstrings: `ConversionRequest.__post_init__` lacks `Returns:` (`conversion_pipeline.py` lines 118-124); nested `load` (318-324) and `write` (326-331) lack `Args:`/`Returns:` | Do now. |
| #42 review, Info | `PipelineStep.role` not validated at run time (`pipeline.py` lines 81-95) | Do now (see below). |
| #40 and #42 reviews, Info | `RecordingReporter` duplicated: `tests/controllers/test_conversion_pipeline_run.py:66`, `test_match_excel_progress.py:30`, `test_match_session_progress.py:32`, `test_pipeline.py:36`, `test_pipeline_properties.py:57`, `test_qif_loader_progress.py:37`, `test_task_runner.py:35`, `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_progress.py:24`; `_assert_events` in four of them | Defer: eight test files with differing hooks (cancel, raising `advance`, raising `finish`); consolidation is test-only churn with no behavior change, and three of the files are at 499-501 lines. |
| #42 review, Info | `pipeline.py` 496, `test_pipeline.py` 499, `test_conversion_pipeline_run.py` now 501 lines | Note for the plan: new tests go in new files. |
| #47 review, Minor | Docstrings of `dispatcher.py` control methods and nested `operation`/`write_merged`/`write_normalized` | Do the two `handlers_session.py` closures that this feature edits; defer `dispatcher.py` (not otherwise touched). |
| #47 review, Info | `TaskManager._start` leaves a registration when `submit` raises (`quicken_helper/sidecar/tasks.py` lines 336-354) | Defer: no current path reaches it; adds a production file. |
| #47 review, Info | `payloads.py` 489 lines | Moot for this feature (not touched). |
| #50 review, Info | `csv_profiles.py` broad `except` and missing return annotations | Do now with 2c. |
| #45 review, Minor | `import/no-unresolved` off in `eslint.config.mjs` | Defer: tooling change, outside cleanup scope. |
| #45 review, Info | 18 moderate npm advisories in transitive dev dependencies | Defer: belongs to Dependabot and item 5. |
| #48 review, Info | `ConvertView.tsx` `getStatus()` without a rejection branch | Defer: shipped adapter cannot reject. |
| #49 review, Info | `app.test.tsx` listener-count assertion | Defer: test-only, optional. |
| #49 FU-1 | Merge list export | Defer: needs a protocol method. |
| #49 FU-2 / #50 review | Task resolution after a sidecar restart (`useSidecarTask.ts`) | Defer: needs a protocol design decision. |
| #40 follow-ups 2-7, #42 follow-ups 2-7 | Export, conversion, apply progress hooks; duplicate QIF read; `DataSession` split; nested progress; cache; versioned config; write-and-replace; merge-flow pipeline | Defer: each is a design feature, not a cleanup. #40 item 1 and #42 items 1 and 5 are moot (sidecar exists; Tk retired; `csv_profiles.py` relocated to `utilities/`). |
| #36 follow-ups 4-9 | Section overwrite, two-`/` unpacking, `!` in a body, `QuickenFile.emit_qif` headers, `transfer_amount` in `legacy_write`, unknown account codes | Defer: each needs a failing test and most touch `qif_file_parser_emitter.py` at 697 lines, which would need a split first. |

`PipelineStep.role` change: in `__post_init__` (`pipeline.py` lines 85-95), after the name check, compare a `str`-typed copy of `self.role` with a module constant `_STEP_ROLES: frozenset[str] = frozenset({"source", "transform", "sink"})` and raise `ValueError(f"pipeline step role must be one of [...], got {role!r}")`. Assign to a `str` variable first (the `ConversionRequest` pattern, `conversion_pipeline.py` lines 125-137), because Pyright strict reports an unnecessary `in` test on a `Literal`-typed value. Update the docstring `Raises:`. `pipeline.py` grows from 496 to about 503 lines, past the 500 guidance tier (no gate fails below 700). Tests go in a new `tests/controllers/test_pipeline_step.py` (`test_pipeline.py` is at 499): an unknown role built through `cast` raises `ValueError`; each valid role constructs.

## 5. Candidate 4 — `ci.yml` Notes from Issue #24

Source: `.dev/active/0024-ci-upgrade-and-dependabot/code-review.2026-12-02T14-57.md` lines 35-37. Current file: `.github/workflows/ci.yml` (348 lines).

1. Cancellation wording. `ci.yml` lines 13-14 still say push and dispatch runs "always complete"; `docs/developer-tooling.md` line 100 repeats it. With `cancel-in-progress: false` for non-PR events (line 17), a newer queued run in the same group replaces an older pending one. Change both texts to: "A superseded pull-request run is cancelled. Push and dispatch runs are not cancelled while in progress; a pending run is replaced by a newer run in the same group." No behavior change.
2. Threshold parser scope. Lines 154-161 search all of `CLAUDE.md`. `CLAUDE.md` `## Trunk and CI` states the step reads `## Coverage Thresholds`. Change the script to slice the text from the `## Coverage Thresholds` heading to the next `^## ` heading and fail with a message when the heading is missing; keep the existing line regex. `CLAUDE.md` needs no edit. The TypeScript reader in `jest.config.cjs` (lines 20-50, per the #45 review) has the same whole-file scope; leave it unchanged and record it, or apply the same slice there (adds one TS config file; not recommended for this feature).
3. `poetry check --lock` order. In job `static-checks`, `Verify poetry.lock is in sync` (lines 91-92) runs after `Install dependencies` (lines 88-89). Move it directly after `Cache virtualenv` (it needs only Poetry and the two files). The Windows job `quality-checks` has no such step; no change there.

Verification: `Workflow lint` (actionlint and the pin check) on the PR run, and a green PR run (rule `modified-workflow-needs-green-run`).

## 6. Candidate 5 — Dependency-review Job

- Action: `actions/dependency-review-action`, release `v5.0.1`. The releases page (fetched with WebFetch) lists `v5.0.1` at commit `bbc44d14a204704ccc493733616cd1e93a0321ec`, the same SHA as the potential entry. The executor re-confirms before use: `gh api repos/actions/dependency-review-action/git/ref/tags/v5.0.1 --jq .object.sha` (if `.object.type` is `tag`, dereference with `gh api repos/actions/dependency-review-action/git/tags/<sha> --jq .object.sha`). The reference is written `uses: actions/dependency-review-action@<40-hex sha> # v5.0.1`, which matches the pin check regex at `ci.yml` line 52. The `5.0.0` tag has no `v` prefix and would fail that regex; do not pin it.
- Precondition: the action needs the dependency graph. GitHub documentation states the action "is available for all public repositories" and that dependency review "becomes available when you enable the dependency graph"; whether the graph is on for this repository is not verified. The orchestrator runs `gh api repos/<owner>/quicken_helper/dependency-graph/sbom --jq .sbom.SPDXID` before planning; a 404 means the item is dropped from this feature (enabling the graph is an owner setting).
- Job shape: run the job on every event and gate the step, not the job:

```yaml
  dependency-review:
    name: Dependency review
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Review dependency changes
        if: github.event_name == 'pull_request'
        uses: actions/dependency-review-action@<sha> # v5.0.1
        with:
          fail-on-severity: moderate
      - name: Record skipped review
        if: github.event_name != 'pull_request'
        run: echo "Dependency review runs on pull_request events only."
```

  A job-level `if:` would report `skipped`, and the gate (lines 340-346) fails on any result other than `success`, so push and dispatch runs would fail. A step-level condition leaves the job `success` on push and dispatch with no change to the gate script. Workflow permissions stay `contents: read` (no `comment-summary-in-pr`, which needs `pull-requests: write`). The action reads the base and head from the `pull_request` payload, which covers both `main` and `epic/**` targets.
- Wiring: add `dependency-review` to `needs:` of `full-run-marker` (line 322) and `ci-required-gate` (line 332). Update `docs/developer-tooling.md` (table near lines 92-98: new row; "the five jobs above" becomes six).
- `CLAUDE.md` `## Trunk and CI` lists the checks and already omits `desktop / TypeScript toolchain` and `Desktop packaging smoke`. Editing `CLAUDE.md` is outside this cleanup; record the stale list as a follow-up for the owner.
- Risk: `fail-on-severity: moderate` may fail a PR on an advisory with no fix. The 18 moderate npm advisories (#45 review) are pre-existing and not introduced by a PR diff, so they do not trigger the action, which reviews only changed dependencies (expected behavior; confirmed on the PR run).

## 7. Current Suite Figures and Launchers

- Latest final-QA evidence on `main` (issue #50, `.dev/active/0050-desktop-packaging-tk-retirement/evidence/qa-gates/`):
  - `final-qc-pytest.2026-12-03T12-33.md`: 1323 passed, 0 failed; line 99.33%, branch 97.60%.
  - `final-qc-jest.2026-12-03T12-34.md`: 56 suites, 581 tests passed; All files 100% statements, branches, functions, lines.
  - The planner reads per-file figures for each touched file from the Phase 0 baseline run of this feature; the #50 per-file table covers only that feature's files (`csv_profiles.py` and `conversion_pipeline.py` at 100/100).
- Launchers (`CLAUDE.md` `## Toolchain`; execution-environment brief):
  - Python: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` (add `--cov --cov-branch --cov-report=term-missing` for coverage; a test-file operand makes it a selection run).
  - TypeScript: `env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest` (add `--coverage`), which the launcher maps to the root `package.json` Jest (`node run-jest.cjs`). Static stages: `npm run format:check`, `npm run lint`, `npm run typecheck`, `npm run lint:arch`.
  - Per-file Jest thresholds: `rowFormat.ts` already has an entry in `jest.config.cjs` (line 106); no new TypeScript file is proposed.

## 8. Recommended Scope (one large-route feature)

Production code files (10):

1. `quicken_helper/controllers/transfer_guard.py` (new)
2. `quicken_helper/controllers/match_excel.py` (553 lines, about +10)
3. `quicken_helper/controllers/category_match_session.py`
4. `quicken_helper/sidecar/context.py`
5. `quicken_helper/sidecar/handlers_session.py` (also the two closure docstrings)
6. `desktop/renderer/merge/rowFormat.ts`
7. `quicken_helper/legacy/qif_writer.py` (`_qif_date_text` only)
8. `quicken_helper/utilities/csv_profiles.py`
9. `quicken_helper/controllers/pipeline.py`
10. `quicken_helper/controllers/conversion_pipeline.py` (docstrings only)

Non-code files (4): `contracts/sidecar-protocol/v1/methods/session.save.schema.json`, `contracts/sidecar-protocol/v1/examples/session.save.finished.json`, `.github/workflows/ci.yml`, `docs/developer-tooling.md`.

Dropped or deferred, with reason: 2a (no production caller; matches Quicken form); 3a reporter double (eight-file test churn, no behavior change); `dispatcher.py` docstrings, `tasks.py` submit leak, ESLint resolver, `ConvertView` rejection branch, `app.test.tsx` assertion (not otherwise touched, optional); #49 FU-1 and FU-2 (protocol design); #36 parser follow-ups 4-9 and #40/#42 design follow-ups (feature-sized; parser items require splitting `qif_file_parser_emitter.py` first); `jest.config.cjs` threshold reader scope and `CLAUDE.md` CI list (recorded follow-ups); legacy duplicate CSV writers (dead code).

Suggested phases: P1 transfer guard (controller and category), P2 sidecar payload, contract, and renderer status line, P3 QIF and CSV fixes, P4 pipeline validation and docstrings, P5 workflow and docs.

## 9. Behavior Semantics and Edge Cases (transfer guard)

- Transfer: stripped category begins with `[` and has a `]` after at least one character. `[]` and `Food:[x]` are not transfers.
- A pair is skipped when the Excel side has splits and the bank transaction holds a transfer at transaction or split level; the bank transaction keeps category, splits, and every other field.
- Count = number of skipped pairs in one `apply_excel_splits` call. Non-transfer pairs produce the same mutation as today. Excel-side bracketed categories are copied as before (user data; out of scope).
- `only_matched` output still includes skipped transfer transactions (they remain matched); they are written unchanged.

## Numeric Derivation Evidence

No numeric count, enumeration, or population is proposed for a `spec.md` acceptance criterion. The figures in this file (line counts, suite counts, the eight `RecordingReporter` copies) are context for planning and are not acceptance assertions; a plan that turns any of them into an acceptance criterion needs its own derivation.

## Pre-Mortem

- Review checklists: a reviewer reports missing `Args:`/`Returns:` sections in touched functions (the #42 and #47 findings) or loop/branch comments in the new guard. Mitigation: every new or edited function carries a full Google-style docstring, and the plan cites `.claude/rules/self-explanatory-code-commenting.md` in each task.
- Coverage: `handlers_session.py`, `context.py`, `match_excel.py`, `category_match_session.py`, and `rowFormat.ts` must keep >= 85% line and >= 75% branch per file, and changed lines must stay covered. Mitigation: Phase 0 records per-file figures; each new branch (transfer skip, null versus integer status, digit-only date, role check) has a positive and a negative test in the same task.
- Mirror parity: tests mirror production paths (`tests/controllers/test_transfer_guard.py` for the new module). The schema and its example change together, and both the Python and TypeScript contract tests read them. The plan changes no fact stated in the execution-environment brief of this repository; the CI job list in `docs/developer-tooling.md` is updated in the same task as `ci.yml`; `CLAUDE.md` is not edited and its stale list is a recorded follow-up.
- File size: `qif_file_parser_emitter.py` (697) is not touched. `pipeline.py` passes 500 (guidance only). `test_pipeline.py` 499, `test_conversion_pipeline_run.py` 501, `test_sidecar_handlers_session.py` 489, `sidecar_harness.py` 486, `test_category_match_session.py` 469: new tests go into new test files; in-place edits are limited to changed assertions.
- Test isolation: tests create no files; `test_csv_profiles.py` uses an in-memory `FakePath`; QIF writer tests use in-memory streams; sidecar tests use the existing in-memory harness. No module-level state is added by the guard.
- CI-only behavior: the dependency-review step runs only on the PR event, and its success depends on the dependency graph being enabled; the precheck in section 6 gates the item. The moved `poetry check --lock` step and the threshold slice run only in CI; a green PR run and `Workflow lint` are the evidence. The frozen-sidecar smoke step depends on `protocol_version` staying `1.0`, which this plan keeps.
- Evidence: CI-dependent acceptance criteria (workflow lint, green run, dependency review on the PR) are checked off only after the PR run, with the run recorded under `evidence/qa-gates/`. The fail-before run of the transfer test is recorded under `evidence/regression-testing/` before the guard lands.

## Automation Feasibility

Fully automatable, no human step, with one condition: the dependency-graph precheck in section 6 is a `gh api` call the orchestrator runs. If it returns a document, the job is added by the executor; if it returns 404, item 5 is dropped from this feature and recorded as deferred (enabling the graph is an owner setting), and every remaining item stays automatable. The action SHA is obtained with `gh api` by the orchestrator or executor; the researcher did not run `gh`.

## Rejected Alternatives

- Per-split-line skipping inside `apply_excel_splits`: rejected; the function replaces the whole split list, and a partial merge needs amount reconciliation that is not specified.
- Guard in the sidecar handler: rejected; the controller is the single write point and is also the unit the tests exercise.
- Protocol minor bump to `1.1`: rejected; no rule requires it, and it would change the handshake constant, the packaging smoke step, and tests for an additive key.
- Job-level `if:` for the dependency-review job with a gate exception: rejected; it reintroduces conditional gate logic that issue #24 removed.
- Removing bracketed names from `extract_qif_categories`: rejected; it would hide transfers from the category listing and manual matching.
