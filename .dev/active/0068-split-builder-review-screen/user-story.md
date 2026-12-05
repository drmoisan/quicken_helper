# `split-builder-review-screen` — User Story

- Issue: #68
- Epic: #62 (all-in-one-helper), child 6
- Owner: repository owner
- Status: Draft (preparation)
- Last Updated: 2026-12-03
- Spec: `.dev/active/0068-split-builder-review-screen/spec.md` (planner decisions SB1 to SB28)

## Story Statement

- As the household bookkeeper, I want each matched retailer purchase split into Quicken categories
  and tags whose amounts add up exactly to the bank charge, so that multi-category purchases no
  longer sit in one category.
- As the household bookkeeper, I want to review the proposed splits with uncertain transactions
  shown first, correct an item's category or a split's tag, and approve the rest in one action, so
  that review takes little time and my corrections are remembered.
- As the household bookkeeper, I want a transaction whose order data does not add up to be flagged
  instead of split by a guess, so that I can trust every split I approve.

## Problem / Why

A Quicken transaction from a multi-category merchant sits in one category even when the matched
retailer order holds items from several categories. After child 3 matches orders to transactions
and child 5 categorizes each item, nothing turns those item categories into Quicken splits whose
amounts sum exactly to the transaction amount, and the owner has no screen to review, correct, and
approve the result. This child implements epic decisions E9, E12, and E14 on top of the upstream
contracts E2 and E3 (storage, settings), E6 (order model, matches), and E8 (categorizer results,
flags, record-correction API).

## Personas & Scenarios

- Persona: household bookkeeper (the repository owner as end user)
  - Keeps the family's finances in Quicken for Windows and buys from several online retailers.
  - Cares about category totals that reflect what was bought, and about amounts that are exact to
    the cent.
  - Has limited time; wants the application to do the work and to ask only about uncertain cases.
  - Is frustrated by manual split entry and by tools that round or guess.
  - Uses the desktop application locally; personal data stays on the local machine.

- Scenario 1: review a mixed purchase
  - Trigger: an order from `Example Store` with groceries, a household item, and a toy has been
    matched to a Quicken charge of `-42.10` and its items categorized.
  - The bookkeeper opens the review view and starts the split build; a progress indicator runs and
    the controls are disabled until it finishes.
  - The row for the charge shows state `pending`. Expanding it shows one split per category and
    tag, each memo listing the item names, with tax and shipping spread across the items and the
    split amounts adding up to `-42.10`.
  - Outcome: the bookkeeper approves the row.

- Scenario 2: correct a category and tag
  - Trigger: an item was categorized with low confidence, so its row is flagged and appears at the
    top of the list.
  - The bookkeeper changes the item's category; the application records a manual correction and
    rebuilds the row. The bookkeeper then sets a tag on one split.
  - Outcome: the row shows the new splits, the correction applies to later purchases of the same
    item, and the bookkeeper approves the row.

- Scenario 3: unreconcilable order
  - Trigger: an order whose stated total does not equal its items, tax, shipping, and fees.
  - The row is flagged with reason `order_unreconciled` and shows items but no splits; it cannot be
    approved.
  - Outcome: the bookkeeper approves every other unflagged row with approve-all-unflagged; the
    flagged row stays for later attention.

All names and amounts in these scenarios are synthetic.

## Acceptance Criteria

- [x] For every synthetic matched transaction that reconciles, the split amounts sum exactly to the signed transaction amount and the result does not depend on item input order, verified by `hypothesis` property tests for the sum invariant and for determinism.
- [ ] By default each transaction receives one split per (category, tag) combination with the item names in the memo, shortened by the deterministic rule of SB16 when it exceeds `SPLIT_MEMO_MAX_LENGTH`; with the split-mode setting set to `per_item`, each item receives its own split.
- [x] Item tax, residual tax, fees, shipping, bottle deposits, and tips are allocated by the rules SB4 to SB10, leftover cents follow the largest-remainder tie order of SB1, and each rule is covered by a named unit test.
- [ ] A transaction whose order data does not reconcile exactly is flagged with a reason code, receives no splits, and cannot be approved; a reconcilable but uncertain transaction receives splits and is flagged for review.
- [x] A refund matched to returned items is split into the returned items' categories and sums exactly to the refund amount.
- [ ] Built splits, item tag overrides, and review state persist through this child's own storage migration and read back as `Decimal`, and re-running the build on unchanged inputs keeps approved rows approved.
- [ ] The review view lists one row per transaction with flagged rows first, expands a row to its splits and items, approves one row or all unflagged rows, edits an item category through the record-correction API, and edits a split tag, verified by component tests in `jsdom`.
- [ ] Editing an item category records a manual correction through the child 5 API and rebuilds the row; editing a split tag rebuilds the row and creates no learned rule.
- [ ] Each new sidecar method listed in the spec has a schema, examples, and contract tests on the Python and TypeScript sides; pre-existing methods are unchanged and `protocol_version` stays `1.0`.
- [ ] Every production file added or modified meets line coverage >= 85% and branch coverage >= 75%.
- [ ] All fixtures and examples are synthetic and the privacy scan stays green.

## Non-Goals

- No export of splits to Quicken and no QIF split output in this epic (held child 9).
- No change to existing sidecar methods, existing schema definitions, or `protocol_version`.
- No learned tag rules and no multiple tags per split.
- No reconciliation tolerance above zero cents.
- No change to the spreadsheet Merge flow beyond reusing its sidecar port and task hook.
