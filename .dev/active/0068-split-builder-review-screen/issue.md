# split-builder-review-screen (Issue #68)

- Date captured: 2026-12-03
- Author: repository owner
- Status: Promoted -> .dev/active/0068-split-builder-review-screen/ (Issue #68)
- Epic: #62 (all-in-one-helper), integration branch epic/all-in-one-helper-integration
- Epic child: 6 of 8, wave 3, complexity band C3

- Issue: #68
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/68
- Last Updated: 2026-12-03
- Work Mode: full-feature

## Problem / Why

A Quicken transaction from a multi-category merchant sits in one category even when the matched
retailer order holds items from several categories. After child 3 matches orders to transactions
and child 5 categorizes each item, nothing turns those item categories into Quicken splits whose
amounts sum exactly to the transaction amount, and the owner has no screen to review, correct,
and approve the result. This child implements epic decisions E9, E12, and E14 on top of the
upstream contracts E2 and E3 (storage, settings), E6 (order model, matches), and E8 (categorizer
results, flags, record-correction API).

## Proposed Behavior

- A pure split builder in `quicken_helper/splits/` turns one matched transaction, its order items,
  and the item categories into splits. Default mode: one split per category and Quicken tag
  combination with the item names in the memo, truncated by a deterministic rule when the Quicken
  memo limit applies. A setting selects one split per item.
- Allocation: item tax is applied as listed; residual order tax is allocated pro rata over taxable
  items; non-tax fees are allocated like tax; tips go to the largest-share category with a defined
  tie rule; bottle deposits stay with their item; shipping follows a stated rule. Split amounts sum
  exactly to the matched transaction amount with a deterministic residual-cent rule. A transaction
  whose order data cannot reconcile is flagged, not forced. All arithmetic uses `Decimal`.
- A split carries everything a QIF split line needs (category, tag, memo, amount) so the held
  return route can export it later. Split tags default to none and are set by a review edit or a
  learned rule.
- Built splits and review state (approved, pending, flagged) are persisted through new E2
  migrations. No export to Quicken in this epic.
- A review view under `desktop/renderer/review/` shows one row per transaction, expandable to
  splits and items, flagged items first, an approve-all-unflagged action, a per-item category edit
  that calls the child 5 record-correction API, and a per-split tag edit.
- Additive sidecar methods (E12, `protocol_version` stays `1.0`): build splits (task), list review
  rows, approve one or all unflagged, edit item category, edit split tag, and the split-mode
  setting, with schemas, examples, and contract tests on both sides.

## Acceptance Criteria (early draft)

- [ ] For every synthetic matched transaction that reconciles, the split amounts sum exactly to the
      transaction amount, verified by property-based tests (`hypothesis`) for the sum invariant and
      for determinism.
- [ ] Default mode yields one split per category and tag combination with item names in the memo
      and a deterministic truncation rule; the per-item setting yields one split per item.
- [ ] Tax, fee, tip, bottle-deposit, and shipping allocation follow the stated rules, including the
      tip tie rule and the residual-cent rule.
- [ ] A transaction whose order data cannot reconcile is flagged and receives no forced splits.
- [ ] Built splits and review state persist through new storage migrations and read back as
      `Decimal`.
- [ ] The review view lists one row per transaction with flagged rows first, expands to splits and
      items, approves one or all unflagged rows, edits an item category through the record-correction
      API, and edits a split tag; component tests run in `jsdom`.
- [ ] The new sidecar methods are additive, `protocol_version` stays `1.0`, and each has a schema,
      an example, and contract tests on the Python and TypeScript sides.
- [ ] All fixtures and examples are synthetic and the privacy scan stays green.

## Constraints & Risks

- Depends on child 3 (order model and matcher) and child 5 (categorizer and rules store), both
  prepared concurrently and not yet merged; their specs on the integration branch are the contract.
- Exact decimal arithmetic only; no binary floating point holds money.
- No personal data in the repository; all fixtures synthetic.
- Coverage thresholds from `CLAUDE.md` apply per new or modified production file.

## Test Conditions to Consider

- [ ] Unit and property-based tests for allocation, residual cents, and determinism
- [ ] Storage repository tests on in-memory SQLite
- [ ] Sidecar contract tests in Python and TypeScript
- [ ] Review view component tests in `jsdom`

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/split-builder-review-screen/` folder from the template
