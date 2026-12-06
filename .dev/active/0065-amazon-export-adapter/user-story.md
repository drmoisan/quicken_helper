# `amazon-export-adapter` — User Story

- Issue: #65
- Owner: repository owner
- Status: Draft
- Last Updated: 2026-12-05
- Spec: `.dev/active/0065-amazon-export-adapter/spec.md`

## Story Statement

- As a user of the desktop helper who shops on Amazon, I want to import the account-data export that Amazon provides, so that each order appears with its items, prices, tax, and shipment charges without manual entry.
- As a user of the desktop helper, I want orders before my sync start date to be skipped and repeated imports of the same export to create no duplicates, so that I can re-import after each new export without cleanup.
- As a user of the desktop helper, I want a changed or damaged export to be rejected with a precise message before any order is saved, and an interrupted import to be completed by importing the same export again, so that I never keep partial or wrong order data.
- As a user of the desktop helper, I want to see progress and be able to cancel an import, so that a large export does not leave the application unresponsive.

## Problem / Why

Amazon purchases appear in Quicken as single transactions that often cover several items in different categories. The all-in-one helper (epic #62) needs itemized Amazon orders in the retailer-neutral order model (decision E6) so that the matcher can pair each charge with a Quicken transaction and later children can categorize and split it. Amazon publishes the user's order history through its official account-data export ("Request Your Data"), which is the only Amazon source in this epic (decision E7); session-based Amazon sync is out of scope.

## Personas & Scenarios

- Persona: household bookkeeper
  - Keeps personal finances in Quicken for Windows and buys frequently on Amazon.
  - Cares about correct item-level data, no duplicate orders, and not sharing credentials with the application.
  - Constraint: Amazon delivers the export by email after a delay; the user downloads it manually.
  - Frustration: one card charge can cover items from different categories and shipments, and one order can produce several charges.
- Scenario: first import
  - The user requests the order data from Amazon and downloads the ZIP archive.
  - In the desktop helper, the user opens the Orders view and chooses the Amazon import panel.
  - The user selects the ZIP file in the file dialog and starts the import.
  - The panel shows progress and then a summary: orders imported, orders skipped before the start date, ignored files, and orders flagged for review.
- Scenario: re-import
  - After a later export, the user imports the new archive. Orders already stored are updated in place and no duplicates appear.
- Scenario: changed export layout
  - Amazon renames or removes a column. The import stops while reading the export, before any order is saved, and the message names the file and the missing and unexpected columns, without showing any order content.
- Scenario: interrupted import
  - The user cancels an import, or saving fails, after some orders were saved. Those orders stay saved. The user imports the same export again, and the stored orders end as after one complete import, with no duplicates.

## Acceptance Criteria

- [x] I can choose an Amazon export ZIP in the Amazon import panel of the Orders view, and the import also works when the export sits inside one nested ZIP or is given as an extracted folder through the sidecar method.
- [x] After an import, each Amazon order shows its items with description, quantity, unit price, line total, and item tax, with every amount exact to the cent.
- [x] An order shipped in several shipments shows one charge per shipment, and orders with unshipped items are flagged.
- [x] Orders in a currency other than USD are not imported and not converted; the result reports how many were skipped.
- [x] Items I returned are marked returned and linked to their refunds when the export includes return and refund files; refunds that cannot be linked to one item are flagged.
- [x] Orders before my sync start date (2025-01-01 by default) are not imported, and cancelled order lines are excluded.
- [x] Importing the same export again creates no duplicate orders, items, or charges.
- [x] If the export is damaged, a required column is missing, or a value cannot be read, the import stops with a message that names the file, the column, and the row number, shows no order content, and saves no order.
- [x] The panel shows progress during the import and lets me cancel it; a cancelled import may leave orders already saved, and importing the same export again completes it without duplicates.
- [x] Each item's line total is its quantity times its unit price before tax; an order whose amounts do not add up to the exported total is flagged for review rather than changed, and an order whose amounts are inconsistent with the order model stops the import with a message naming the file and row.
- [x] The import result lists the ignored files and any unrecognized columns, and no address or payment detail appears in the result, the messages, or the logs.

## Non-Goals

- No automatic sign-in to Amazon and no session-based Amazon sync; the user requests and downloads the export manually.
- No import of digital-content orders or cart history; they are listed as ignored.
- No currency conversion.
- No folder picker in the panel; the panel selects a ZIP file.
- No categorization, splitting, or write-back to Quicken; those belong to other features of the epic.
