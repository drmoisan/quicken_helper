# qif-account-block-round-trip (Issue #36)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0036-qif-account-block-round-trip/ (Issue #36)
- Source: `.dev/active/0034-data-model-defects-found-by-coverage-research/evidence/other/deviation.F3-round-trip.2026-12-03T00-02.md` and `evidence/other/follow-ups.2026-12-03T00-22.md` in the same folder

- Issue: #36
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/36
- Last Updated: 2026-12-03
- Work Mode: full-bug

## Problem / Why

Text emitted by `QTransaction.emit_qif(with_account=True, with_type=True)` is not read back by `QifFileParserEmitter.parse`: the parse returns no transaction. `QAccount.qif_entry(with_header=True)` writes a `D<description>` line in the account block even when the description is empty. `QifFileParserEmitter._is_account_list` treats a `!Account` header as the start of a transaction section only when the line four positions after it starts with `!Type:`; with the `D` line, `!Type:` is five positions after `!Account`, so the block is classified as an account list and its transactions are skipped. Observed by a probe run during issue #34 (recorded in the deviation file above).

Related observations recorded during issue #34, not confirmed as defects:

- `to_dict` writes `date` as ISO text and the legacy writer prints it verbatim (`D2025-01-02`); Quicken readers typically expect `m/d'yy`.
- `QTransaction.is_valid` rejects a transaction with amount zero, so one zero-amount parsed transaction fails a whole Convert run.
- A `$` line inside `!Type:Invst` is read as `transfer_amount`.
- The legacy writers ignore the `tag` key on the transaction and on each split, so Convert and Merge output drops tags (review of pull request #35).
- A parsed transaction with no category and no splits fails `is_valid()`, and one such transaction fails a whole Convert run or Merge save (review of pull request #35).
- No test sends a Merge-shaped transaction carrying `ExcelSplit` splits through `legacy_write` (review of pull request #35).

## Expected Behavior

- A file emitted with an account block and a type header parses back into the same transactions.
- Each related observation is either confirmed with a failing test and fixed, or declined with a reason.

## Acceptance Criteria (early draft)

- [ ] A regression test parses, emits with `with_account=True, with_type=True`, and re-parses a transaction; it fails before the fix and passes after it.
- [ ] Account blocks with optional lines (`D`, `L`, `/`, `$`) before `^` are classified correctly, and real account lists are still classified as account lists.
- [ ] Changed files meet the coverage thresholds stated in `CLAUDE.md`.

## Constraints & Risks

- The section heuristic also serves files exported by Quicken; a change must keep those parsing as before.

## Next Step

- [ ] Promote to GitHub issue (bug report template)
- [ ] Create the active bug folder from the template
