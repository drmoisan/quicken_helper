# `order-model-matcher` — User Story

- Issue: #64
- Owner: repository owner
- Status: Draft
- Last Updated: 2026-12-03
- Spec: `.dev/active/0064-order-model-matcher/spec.md`

## Story Statement

- As the owner reconciling retailer orders with Quicken transactions, I want each itemized order paired automatically with the Quicken transaction that paid for it, so that later steps can split that transaction by item category without my looking up each order by hand.
- As the owner, I want every pairing the helper is not certain about to be listed for my review instead of guessed, so that no transaction is attached to the wrong order.
- As the owner, I want to pair or unpair an order charge myself and have the helper remember that decision, so that a later matching run does not undo it.
- As the owner, I want importing the same order data again to change nothing, so that I can re-run an import at any time without creating duplicates.

## Problem / Why

The all-in-one helper epic (#62) needs one retailer-neutral representation of itemized orders and a reliable way to pair each order's charges with the Quicken transactions that paid for them. Without a shared order model, every retailer adapter (Amazon, Target, Walmart, receipts) would define its own shapes, and the categorizer and split builder would have nothing stable to consume. Without a matcher, an itemized order cannot be attached to the bank transaction whose amount must be split by category.

## Personas & Scenarios

- Persona: the owner reconciling retailer orders with Quicken transactions.
  - Who: the single user of this Windows desktop application, who exports transactions from Quicken to QIF and buys from several online retailers with a checking account and a credit card.
  - Cares about: exact amounts to the cent, transactions attached to the right order, and as little manual work as possible.
  - Constraints: keeps all financial data local; the repository is public, so nothing personal is committed; reviews only what the helper cannot decide.
  - Goals and frustrations: wants multi-category retailer purchases split correctly; is frustrated that one card charge for a mixed order sits in a single category, and that a retailer may bill one order as several shipments on different days.
  - Context and motivation: syncs orders from 2025-01-01 onward and runs the helper after each Quicken export.

- Scenario 1: automatic pairing of a multi-shipment order.
  - The owner has loaded a QIF export in the application, and order `SYN-ORDER-0001` from `example-retailer`, dated 2025-03-02, has been imported with two charges, `25.00` and `15.00`.
  - The owner opens the Orders view and selects "Run matching".
  - The helper finds one card transaction of `-25.00` on 2025-03-03 and one of `-15.00` on 2025-03-05, each the only fit for its charge, and pairs both.
  - The order shows the status `matched`; the detail pane lists both transactions.

- Scenario 2: an uncertain pairing is flagged.
  - Two imported orders, `SYN-ORDER-0002` and `SYN-ORDER-0003`, each have a `30.00` charge within the same days, and the QIF holds two `-30.00` transactions in that range.
  - After "Run matching", both orders show `review`; each review row lists both transactions as candidates and the reason `ambiguous`.
  - The owner checks the retailer's order page, then pairs each charge with the correct transaction. Both orders become `matched`, and the pairs are marked manual.

- Scenario 3: correcting a wrong automatic pair.
  - The owner sees that an automatic pair is wrong and selects unpair on it.
  - The pair is removed and the helper records the rejection. The next matching run does not pair that charge with that transaction again; the charge appears in review until the owner pairs it.

- Scenario 4: a refund.
  - Order `SYN-ORDER-0004` has a returned item and a refund of `12.00` dated 2025-04-10. The QIF has a `+12.00` credit on 2025-04-12.
  - After "Run matching", the refund is paired with the credit. A second refund recorded without a date is listed in review with the reason that its refund date is unknown.

- Scenario 5: re-import and older orders.
  - The owner imports the same order data again; the summary reports every order as unchanged and no pairing is lost.
  - An order dated 2024-12-20 in the data is skipped at import and is never matched, because it falls before the sync start date of 2025-01-01.

## Acceptance Criteria

- [x] When I import order data, each order is accepted only when its item totals, subtotal, tax, shipping, fees, discounts, total, and charges agree to the cent; an order whose source omits a value is accepted and shows which checks could not be verified.
- [x] When I import the same order data a second time, the import summary reports every order as unchanged, and no order, item, or manual pair is duplicated or lost.
- [x] Orders dated before the sync start date (2025-01-01 by default) are skipped at import, are reported in the import summary, and are never matched.
- [x] When I run matching, an order charge is paired with a Quicken transaction only when the transaction is a debit of exactly the charge amount dated from the order date through 5 days after, and no other order charge fits that transaction and no other transaction fits that charge.
- [x] An order billed as several shipments is paired with several transactions, one per charge.
- [x] A refund is paired only with a credit of exactly the refund amount dated from the refund date through 5 days after; a refund without a date is listed for review and not paired.
- [x] Every charge or refund the helper cannot pair with certainty is listed for review with its reason (several possible transactions, no possible transaction, or an unknown refund date) and the candidate transactions; the helper never guesses.
- [x] A Quicken transaction is never paired with more than one order charge or refund.
- [x] Running matching twice on the same orders and transactions gives the same pairs and review list, regardless of the order in which the data was loaded.
- [x] I can pair a reviewed charge or refund with a transaction of the exact amount and sign even outside the date window, and the helper refuses a transaction that is already paired, is a transfer, or has a different amount, and tells me why.
- [x] When I unpair a pair, the next matching run does not pair the same charge and transaction again, and my manual pairs remain after later matching runs.
- [x] Matching without a loaded QIF file, or with a QIF file that has no account block, tells me what is missing before any work starts.
- [x] The Orders view lists each order with its date, retailer, order identifier, total, and match status, shows the items, charges, refunds, and pairs of a selected order, and offers "Run matching" with progress and cancellation.
- [x] The Orders view shows a Sources area, which states that no order sources are registered until retailer import panels are added by later features.
- [ ] Every example order, transaction, and identifier in the repository is synthetic, and the repository privacy scan passes.

## Non-Goals

- No retailer import (Amazon, Target, Walmart, receipts); those are later features that register panels in the Sources area.
- No item categorization, split building, or review screen.
- No change to how Quicken QIF files are parsed, and no export back to Quicken.
- No change to the spreadsheet Merge flow.
