# `target-walmart-sync-receipts` — User Story

- Issue: #69
- Owner: repository owner
- Status: Draft
- Last Updated: 2026-12-05 (owner directive OD-25: an order or receipt whose amounts do not add up
  is reported and not stored)

## Story Statement

- As the user of the desktop application, I want my Target and Walmart order history synced from
  my own logged-in session, so that each retailer transaction in Quicken can be matched to its
  items and split by category.
- As the user of the desktop application, I want to import a receipt by pasting its text or
  choosing a PDF, so that purchases from other merchants have item detail without manual typing.
- As the user of the desktop application, I want an order or receipt whose amounts do not add up to
  be left out of my data and listed with its reason and its stated amounts, instead of guessed,
  stored, or blocked by a prompt, so that only correctly read orders are stored and I can see what
  was not imported.

## Problem / Why

Target and Walmart purchases appear in Quicken as single transactions with no item detail, so
multi-category purchases cannot be split or categorized. Neither retailer offers an order-history
export comparable to the Amazon archive, and receipts from other merchants carry item detail that
is currently typed by hand. Child 7 of epic #62 (all-in-one-helper) closes this gap under decisions
E10, E6, E12, E13, and E14 of the epic manifest. The technical contract is in `spec.md` of this
folder; decision and rule numbers below (D2, R5, and so on) refer to it.

## Personas & Scenarios

- Persona: the application user (the repository owner in the role of a household Quicken user).
  - Keeps household accounts in Quicken for Windows and exports them to QIF.
  - Cares about correct category splits and exact amounts.
  - Constraints: wants little manual work; does not accept automated handling of a retailer login
    challenge; keeps all personal data out of the repository.
  - Frustration: one retailer transaction covers several categories and cannot be split without
    typing each item.

- Scenario 1, first sync of a retailer with login: the user opens the Orders view, selects the
  Target panel, and presses `Sync now`. The retailer window appears with the retailer's login
  page. The user signs in. When the order-history page loads, the window is hidden, the panel
  shows `syncing`, and then the panel shows the time of the sync and the number of imported
  orders. The user repeats the steps in the Walmart panel; the two retailers do not affect each
  other.

- Scenario 2, optional stored login: the user enters a user name and password in the retailer
  panel and stores them. At the next login page the application fills the login form. The user
  presses the retailer's sign-in control. The user can clear the stored login at any time.

- Scenario 3, challenge pause: during a sync the retailer presents a verification page. The panel
  shows `challenge shown` and the retailer window appears. The application does nothing in the
  page. The user completes the verification; when the order-history page loads, the sync
  continues. The other retailer's sync is not interrupted.

- Scenario 4, start-up sync: the user starts the application. Each retailer that has synced
  successfully before starts a sync without any action. A retailer whose session is still valid
  syncs with no window. A retailer that needs a login or shows a challenge changes its panel
  status and offers `Show window`; no window opens until the user presses it.

- Scenario 5, receipt paste: the user copies the text of a receipt, pastes it into the receipt
  panel, and presses `Import`. The panel shows the numbered lines with their kinds and the status
  `imported`.

- Scenario 6, receipt PDF: the user chooses a PDF receipt with a text layer in the receipt panel
  and presses `Import`. The result is the same as for pasted text. A scanned PDF without a text
  layer is rejected with a reason.

- Scenario 7, receipt that is not imported: the user imports a receipt whose lines do not add up
  to the stated subtotal, or that can be read in more than one way. The panel shows the status
  `not imported`, the reason, the flags, the stated amounts, and every line. Nothing is stored,
  nothing is guessed, and no prompt appears.

- Scenario 8, synced order that is not imported: a synced order's items do not add up to its
  stated subtotal. That order is not stored, the other orders are, and the retailer panel lists
  the order with its reason and stated amounts.

Synthetic receipt used in the criteria below (invented values):

```text
EXAMPLE MARKET
2026-01-15
Example Widget 6 PK 4.00
Example Soda 2.00
2 @ 1.00
BOTTLE DEP 0.10
SUBTOTAL 6.00
TAX 0.25
TOTAL 6.35
```

## Acceptance Criteria

Every criterion is verified by a unit test or a contract test with fakes and synthetic input. The
match between the retailer profiles and the live sites is a known risk and is not a criterion
(`spec.md` D5).

### Flow 1: first sync of each retailer with login

- [x] The Target panel and the Walmart panel appear in the Orders source registry, and each shows `idle` with a `Sync now` action before any sync.
- [x] Pressing `Sync now` in a retailer panel sends a `start` command for that retailer only, and the panel shows `syncing` when the status arrives.
- [x] When a login page is detected in a sync started by the user, that retailer's status becomes `login required` and the retailer window is shown.
- [x] While the status is `login required`, the application loads no URL, sends no input, and submits no form in the retailer window.
- [x] When the order-history page is reached after the user signs in, the retailer window is hidden and the status returns to `syncing`.
- [x] After a successful submission the panel shows `idle` with the sync time and the number of imported orders, and the orders are stored through the import service from the sync start date (default `2025-01-01`).
- [x] A second sync of the same synthetic captures creates no additional order.
- [x] A sync of one retailer changes nothing in the other retailer's status, window, or stored data.
- [x] When the captured payload has an unknown shape, the panel shows `error` with the unknown-shape sentence, no order is imported, and the panel offers `Sync now` again.
- [x] The retailer window has no preload bridge, and no status delivered to the panel contains page content, a URL, or a payload value.
- [x] A synced order whose items do not add up to its stated subtotal, or whose parts do not add up to its stated total, is not stored while the other orders of the sync are, and the panel lists it with its order identifier, reason, and stated amounts.

### Flow 2: optional stored login

- [x] With nothing stored, the retailer panel shows the stored-login option (the existing `retailers.<id>.store_password` setting) as off for each retailer.
- [x] Storing a user name and password in one retailer's panel turns the option on for that retailer only, and the panel never displays the stored password or receives it from the application.
- [x] With the option on, the login form is filled once when the retailer window is visible on a login page with a single visible password field, and no sign-in control is activated.
- [x] With the option off, or on a page that is not a login page of the retailer's allowlisted host, nothing is inserted.
- [x] Clearing the stored login removes both stored values and turns the option off.

### Flow 3: challenge pause

- [x] When a challenge page, an unrecognized page, or a 403 or 429 response is detected in a sync started by the user, that retailer's status becomes `challenge shown` and the retailer window is shown.
- [x] While the status is `challenge shown`, the application loads no URL, sends no input, inserts no stored login, and does not retry, for any elapsed time on the fake scheduler.
- [x] A page that shows both a challenge signal and a login signal is treated as a challenge.
- [x] When the order-history page is reached after the user completes the challenge, the window is hidden and the sync continues from `syncing`.
- [x] A challenge pause of one retailer does not stop or delay a sync of the other retailer.
- [x] Pressing `Cancel` during a pause, or closing the retailer window, returns the retailer to `idle` with the outcome `cancelled` and imports nothing.

### Flow 4: start-up sync

- [x] At application start, after the sidecar is ready, a sync starts for each retailer that has a recorded successful sync and for no retailer without one.
- [x] A start-up sync whose session is still valid completes without the retailer window being shown.
- [x] A start-up sync that detects a login page sets the status `login required`, does not show the retailer window, and the panel offers `Show window`.
- [x] A start-up sync that detects a challenge sets the status `challenge shown`, does not show the retailer window, and the panel offers `Show window`.
- [x] Pressing `Show window` shows the retailer window and leaves the status unchanged.
- [x] No sync starts from a timer: with the application idle and the fake scheduler advanced, no sync is requested.
- [x] When the sidecar is busy with another task at start-up, the submission waits and is retried, and the panel shows `syncing`.

### Flow 5: receipt paste

- [x] The receipt panel appears in the Orders source registry with a text area, a PDF file input, a merchant field, a purchase-date field, and an `Import` action.
- [ ] Importing the synthetic receipt above returns status `imported` with no flag, nine numbered lines whose texts equal the pasted lines, merchant `EXAMPLE MARKET`, and purchase date `2026-01-15`.
- [ ] In that result, `Example Widget 6 PK` has quantity 1 and line total `4.00`; `Example Soda` has quantity 2, unit price `1.00`, and line total `2.00`; and `BOTTLE DEP 0.10` is a separate deposit line linked to the `Example Soda` line.
- [x] In that result, the stored order has subtotal `6.00`, tax `0.25`, fees `0.10` (the bottle deposit, which lies outside the stated subtotal), and total `6.35`, the order passes every construction check, and every amount is an exact decimal.
- [ ] A merchant or purchase date entered in the panel fields replaces the value read from the receipt text.
- [x] Importing the same text a second time creates no additional order.
- [x] Pasted text above the text cap is rejected with the reason `too_large` and nothing is imported.

### Flow 6: receipt PDF

- [x] Choosing a synthetic PDF with a text layer and pressing `Import` sends the file content as base64 and returns the same lines and status as the same text pasted.
- [x] A PDF above the size cap is rejected in the panel before it is read, and the sidecar rejects an oversize or malformed base64 value with -32602.
- [x] An encrypted PDF, a PDF with no text layer, and a file that is not a PDF each end in the `failed` panel state with the reason `encrypted_pdf`, `no_text_layer`, or `invalid_pdf`, and nothing is imported.

### Flow 7: receipt that is not imported

- [ ] Changing `SUBTOTAL 6.00` to `SUBTOTAL 6.50` in the synthetic receipt returns status `not_imported` with the flag `unreconciled`, every line, quantity 1 on every item, and stated subtotal `6.50`, tax `0.25`, and total `6.35`, and stores no order.
- [ ] A receipt in which a standalone count marker fits the item above and the item below returns status `not_imported` with the flag `ambiguous`.
- [ ] A receipt with no subtotal line or no total line returns status `not_imported` with `subtotal_missing` or `total_missing`.
- [x] No receipt with a flag is stored, whether or not it has a merchant and a date; a receipt with no merchant or no date in the text or the fields returns `not_imported` with `merchant_missing` or `date_missing`.
- [x] The `not_imported` view of the panel shows the reason, each flag, the stated amounts, and every numbered line with its kind, and no dialog or prompt is opened at any step of an import.

## Non-Goals

- No bypass, automation, or retry of a retailer login challenge, CAPTCHA, or multi-factor prompt.
- No background service and no timer-driven sync.
- No session sync for Amazon (child 4 reads the official export).
- No photo or OCR receipt input; a PDF needs a text layer.
- No categorization, split building, or review screen (children 5 and 6).
- No guarantee that the retailer profiles match the live sites at delivery (`spec.md` D5, risk K1).
- No licence file for the repository (`spec.md` D6, risk K3).
- No change to an existing sidecar method, schema, channel, or bridge member.
