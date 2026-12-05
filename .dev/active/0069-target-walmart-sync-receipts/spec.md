# target-walmart-sync-receipts — Spec

- **Issue:** #69
- **Parent (optional):** #62 (epic all-in-one-helper, child 7)
- **Owner:** repository owner
- **Last Updated:** 2026-12-05
- **Status:** Draft
- **Version:** 0.2 (revised after the `premise_falsified` stop at plan task [P0-T4]; owner
  directive OD-25 applied: an order or receipt whose stated amounts do not reconcile is reported
  and not stored, and no review flag is stored)

## Overview

Target and Walmart purchases appear in Quicken as single transactions with no item detail, so
multi-category purchases cannot be split or categorized. Neither retailer offers an order-history
export comparable to the Amazon archive, and receipts from other merchants carry item detail that
is currently typed by hand.

This feature adds three order sources to the Orders view:

- Session sync for Target and for Walmart, run in the user's own logged-in Electron session.
- Receipt import from pasted text or a PDF with a text layer.

Epic decisions implemented or extended: E10 (session sync and receipts), E6 (three
`OrderSourceAdapter` implementations), E12 (additive sidecar methods), E13 (one PDF text
extractor), E14 (three source panels). Epic decisions consumed: E3 (settings and `CredentialStore`,
child 1), E6 (order model, import service, sync start date, child 3), E2 (migration registration,
child 1), E1 (package layout). Desktop layer rules D6 and D7 of `CLAUDE.md` apply unchanged.

Design source: `research/research.2026-12-03T17-19.md` in this feature folder. Section numbers
cited as "research N.N" refer to that file.

## Terms

- Retailer: one of the identifiers `target`, `walmart`.
- Retailer profile: a data module per retailer holding the partition name, host allowlist,
  order-history start URL, URL templates, capture rules, login path patterns, and challenge path
  patterns.
- Capture: one response body accepted by a capture rule, as `{kind, rule, body}`.
- Retailer content: response bodies, page text, page URLs, cookies, headers, and any value or key
  name read from a retailer response.
- Paused state: `login_required` or `challenge_shown`.

## Decisions

Planner decisions (fixed for this spec):

| # | Decision | Rationale |
|---|---|---|
| D1 | Capture is passive: `webContents.debugger` reads the bodies of the page's own responses that match a capture-rule allowlist; main-process navigation is limited to `loadURL` of profile URL templates. `ses.fetch`, `net.request`, `webRequest`-only capture, and `executeJavaScript` data extraction are not used. | Research 2.4: no request is composed by the application, so no undocumented header or token is replicated, and a login or challenge page appears in the same window. |
| D2 | A sync started at application start that meets a login page or a challenge moves to the matching status and does not open the retailer window; the panel offers a `Show window` action. A sync started by the user shows the retailer window when a login page or a challenge is detected. | Owner rule on minimal interaction; E10 is kept because the page is shown whenever the user acts. |
| D3 | Child 1 exposes no sidecar method that writes a credential, so this child adds the methods that set, clear, and report the stored login. The opt-in is the existing child 1 setting `retailers.<id>.store_password` (default `false`), written through the existing `update_settings` service; no new settings key is added. The password is stored under the child 1 key `retailer_password_key(<id>)`; the user name, for which child 1 has no key, is stored under the feature-owned key `CredentialKey("quicken_helper/retailer/<id>", "username")`. The password value is read only by the Electron main process for the form fill and is never sent to the renderer. The fill inserts text into the login form and never submits a form, and nothing is inserted into a challenge or multi-factor form. | E3 (off by default, `CredentialStore` only); a read path limited to the main process keeps the secret out of the renderer. |
| D4 | PDF input crosses JSON-RPC as base64 bytes with a cap of 8 MiB decoded. The PDF library is `pypdf`, added as a runtime dependency; the reason is stated in the pull request body (E13), and the frozen sidecar is verified by the `Desktop packaging smoke` CI job. | Planner decision (overrides the path-based default of research 5.3); the cap keeps the encoded request below the 16 MiB line limit used in the other direction. |
| D5 | Live-site correctness of retailer URLs, capture rules, patterns, and payload key names is a documented known risk and is not an acceptance criterion. An unknown payload shape fails closed with a value-free shape report and imports nothing. | Research R1: no retailer page or response can be observed in development or CI. |
| D6 | The licence of `pypdf` (BSD-3-Clause, per the PyPI metadata read by research 4.2) is recorded here. The repository has no `LICENSE` file; this is recorded as a risk for the owner, and no licence file is added. | A licence choice for the repository is an owner decision. |
| D7 | The scope is one atomic plan with a `## Size Justification` (research section 7 estimates about 32 tasks). The child is not split. | The epic manifest lists one child; a split needs an epic-level change. |

Spec refinements (not stated by research or the planner; added to make the criteria testable; the
planner may revise them):

| # | Refinement | Rationale |
|---|---|---|
| D8 | A receipt with any flag (R5, R7) is returned with status `not_imported` and `stored: false` and is not stored. Its result carries one not-imported entry (D14) with reason `receipt_flagged`, the flags, and the stated amounts. | Owner directive OD-25: totals that add up are the exit criterion of the importer. No prompt blocks processing: the result is returned and the user may re-import with a field filled. |
| D9 | The value-free shape report of an unknown payload shape is logged and persisted by the sidecar only. The error data returned over the protocol holds the retailer, the reason code, and the capture rule identifier. The not-imported report of D14 is the only retailer-derived data in a protocol result; it holds order identifiers, reason codes, flags, and stated amounts as decimal strings, and never a key name, body, URL, or page text. | The existing notification forwarder can deliver `task.finished` to the renderer; key paths are derived from retailer content and therefore stay out of that route. The owner directs that orders which are not imported are shown to the user (OD-25). |
| D14 | Report and skip (OD-25). An order or a receipt is stored only when it satisfies every construction check of the merged child 3 model (`evaluate_order` in `quicken_helper/orders/invariants.py`) and, for a receipt, carries no flag. Any other order or receipt is not stored and is reported as one not-imported entry `{order_identifier, reason, flags, stated}`: `reason` is the failed check name raised by `OrderInvariantError` (`identity`, `finite`, `positivity`, `item_line_total`, `items_subtotal`, `order_total`, `charges_total`) or `receipt_flagged`; `flags` lists the receipt flags (empty for a retailer order); `stated` holds `subtotal`, `tax`, `shipping`, `fees`, `discounts`, and `total` as the amounts read from the source, each a decimal string or null. No review flag is stored anywhere, and no table is added for one. | The merged child 3 `Order` raises `OrderInvariantError` for an unreconciled order and has no flag field; child 3 files are not changed by this feature. |
| D15 | Amount mapping. Charges that a source states outside its items (bag fees, bottle deposits outside the stated subtotal, tips, delivery and service fees) are added into the scalar `Order.fees`, because the merged model has no tip field, no labelled fee entries, and no deposit link. An amount whose source keys are all absent stays `None` (the model then records the check as unverified); no amount is invented, and no stated amount is changed to make a check pass. One field is re-expressed rather than copied: a receipt's stated subtotal is net of its discount lines, while the model's `subtotal` is the gross sum of item line totals before `discounts`, so the receipt `subtotal` is the gross sum that the R5 subtotal check has already proven. The exact mappings are P8 and R9. | Correct parsing must make legitimate orders reconcile against `items_subtotal` (sum of item `line_total` equals `subtotal`) and `order_total` (`subtotal + tax + shipping + fees - discounts` equals `total`). |
| D10 | The order identifier of a receipt is `receipt-` followed by the first 16 hexadecimal digits of the SHA-256 of the newline-normalized receipt text. | The E6 import is keyed by retailer and order identifier; a content-derived identifier makes a repeated import of the same receipt idempotent. |
| D11 | A `QTY <n>` or group-price marker is accepted only when the line total divided by `n` is exact to two decimal places. | E6 `OrderItem` carries a unit price; an inexact unit price would require rounding. |
| D12 | A submission holds at most 200 captures and each body at most 4 MiB of characters. The main process enforces the same limits before submitting and ends the sync in `error(capture_limit_exceeded)` when one is exceeded. | A bound on the request size; a partial submission would import part of an order history whose remaining pages were never parsed. |
| D13 | When a detail-page URL template needs an order identifier, a pure profile function may read it from an accepted list capture. The value is used only to fill the template, is validated against the pattern `^[A-Za-z0-9-]{1,64}$`, and is never logged or sent to the renderer. | Navigation must stay limited to profile templates (D1), and detail pages cannot be reached without an identifier. |

## Upstream Contract (merged)

Children 1 (storage-settings-foundation) and 3 (order-model-matcher) are merged on the integration
branch. Version 0.1 of this spec assumed names that the merged code does not provide (a stored
review flag, atomic import per submission); the execution stop recorded in
`evidence/other/execution-stop.2026-12-05T09-17.md` and the map in
`evidence/baseline/upstream-contract.2026-12-05T09-17.md` are the source of this table.

Rule: execution re-reads these interfaces on the execution branch before the first task that uses
them and adapts a renamed symbol or import path without changing the behavior stated in this spec.
A difference that cannot be adapted without a behavior change is a `premise_falsified` stop. No
file of child 3 (anything under `quicken_helper/orders/` outside `quicken_helper/orders/adapters/`,
and any child 3 test) is edited by this feature.

| Merged name | Owner | Use in this feature |
|---|---|---|
| `Order`, `OrderItem`, `OrderCharge` in `quicken_helper/orders/model.py`; `evaluate_order` and `OrderInvariantError` (attribute `check`) in `quicken_helper/orders/invariants.py` | child 3 | Adapter output. Construction runs the checks; a failure is a not-imported entry (D14). |
| `OrderSourceAdapter` in `quicken_helper/orders/adapter.py`: input given at construction, property `retailer`, `read(*, progress, cancellation) -> Sequence[Order]` | child 3 | Implemented by the Target, Walmart, and receipt adapters. Each adapter parses its whole input at construction and also exposes its not-imported entries. |
| `OrderImportService(repository, *, sync_start)` and `import_from(adapter, ...) -> ImportSummary` (`read_count`, `inserted_count`, `updated_count`, `unchanged_count`, `skipped_before_start_count`) in `quicken_helper/orders/import_service.py` | child 3 | Called once per submission or receipt after all parsing succeeds. It writes each order in its own transaction (not one transaction per call) and skips orders dated before `sync_start`; receipts use `date.min`. |
| `OrdersBackend.orders` (`OrderRepository`) from `SidecarServices.orders_backend` through `SidecarState.require_orders` (`quicken_helper/sidecar/context.py`) | child 3 | The repository passed to the import service. |
| `Settings.orders.sync_start_date` (default `2025-01-01`), read through `SidecarServices.read_settings` | child 1 | Sync start of `orders.sync.submit`, read at call time; reported by `orders.sync.status`. |
| `retailers.<id>.store_password` (`retailer_settings`), written through `SidecarServices.update_settings`, whose default applies `apply_retailer_password_policy` | child 1 | The stored-login opt-in (D3). |
| `CredentialStore`, `InMemoryCredentialStore`, `CredentialKey`, `retailer_password_key`, `CredentialStoreUnavailableError` in `quicken_helper/credentials/store.py`; `set_retailer_password` in `quicken_helper/credentials/policy.py` | child 1 | Stored password; the user name uses the feature-owned key of D3. |
| `MIGRATION_PROVIDERS` in `quicken_helper/storage/catalog.py` | child 1 | One provider is appended for the `retailer_sync_history` migration; this is the one child 1 file this feature edits. |
| Method namespace `orders.*` (taken: `orders.list`, `orders.get`, `orders.match.*`) | child 3 | This feature uses `orders.sync.*` and `orders.receipts.*`; no collision. |
| `ORDER_SOURCES` and `validateOrderSources` in `desktop/renderer/orders/sources.ts`, entries `{ id, label, Panel }` | child 3 | One entry per panel. |

## Behavior

### Session sync

1. The Electron main process owns, per retailer, one persistent session partition
   (`persist:retailer-target`, `persist:retailer-walmart`), one hidden retailer window, one
   debugger attachment, one controller, and one state value. Nothing is shared between retailers.
2. A sync starts in two ways only: the user's `Sync now` action (origin `user`), and once per
   application run after the sidecar first reports `ready` (origin `startup`). No timer starts a
   sync, and no background service exists.
3. The start-up sync calls `orders.sync.status` and starts a sync for each retailer whose
   `last_success_at` is not null. A retailer that has never synced successfully is not started at
   start-up. A failed status call starts no start-up sync.
4. During `syncing` the main process loads the profile's order-history start URL and then further
   URLs built from profile templates. The debugger reads a response body only when the response
   matches a capture rule (host, path pattern, status 200, and the body kind's MIME type). Bodies
   outside the allowlist are never read.
5. Each main-frame navigation is classified by `classifyPage` (section `## Sync State Machine`).
   A login page or a challenge pauses that retailer only. In a paused state the controller performs
   no navigation, no input event, no form submission, and no retry; the only resume path is the
   page reaching an order-history URL through the user's own action.
6. When the last page has settled and at least one capture was accepted, the main process sends
   `orders.sync.submit`. The sidecar parses every capture, builds each order through the model
   (an order that fails a construction check becomes a not-imported entry, D14), and imports the
   built orders through the child 3 import service in one call, which skips orders dated before
   the sync start date.
7. An unknown payload shape fails the whole submission; nothing is imported (D5).
8. The renderer receives only the status object of `## Sync State Machine` and the result of
   `orders.sync.status`. The only retailer-derived data it receives is the not-imported report of
   the last submission (D9, D14).

### Stored login (optional, off by default)

1. The retailer panel can store a user name and password for a retailer and can clear them. The
   renderer can never read either value back.
2. The fill runs at most once per entry into `login_required`, at the moment the retailer window
   is visible in that state, and only when every precondition holds: the opt-in is enabled; the
   main-frame URL is `https:`, its host is in the profile allowlist, and its path matches a login
   pattern; and the constant locator script reports a single visible password input in the main
   document.
3. The fill focuses a field through a constant isolated-world script and inserts text with
   `webContents.insertText`. The secret is never placed in script source. No submit, click, or key
   event is sent.
4. Nothing is inserted in `challenge_shown`, in a subframe, or when the locator reports zero or
   several visible password inputs.

### Receipt import

1. The receipt panel accepts pasted text or one PDF file, plus optional merchant and purchase-date
   fields. The renderer reads the chosen PDF with the browser `File` interface, encodes it as
   base64, and sends it through the existing `invoke` bridge member.
2. The sidecar extracts text from a PDF with `pypdf`, then applies the rules of
   `## Receipt Parsing Rules` to the text.
3. A reconciled receipt is mapped to one order (R9) and imported through the child 3 import
   service. A receipt with a flag, or whose order fails a construction check, is not stored; its
   result shows every line, quantity 1 on every item, and one not-imported entry (D8, D14). No
   prompt is shown at any point.
4. Photo and OCR input are non-goals; a PDF without a text layer is rejected with a reason.

## Inputs / Outputs

### Settings (local settings file of child 1; nothing in the repository)

No settings key is added by this feature.

| Key | Type | Default | Owner | Use |
|---|---|---|---|---|
| `orders.sync_start_date` | ISO date | `2025-01-01` | child 1 | Orders dated before it are skipped by the import service and counted. Not applied to receipts. |
| `retailers.target.store_password` | boolean | `false` | child 1 | Stored-login opt-in for Target; set by `orders.sync.set_login` and `orders.sync.clear_login`. |
| `retailers.walmart.store_password` | boolean | `false` | child 1 | Stored-login opt-in for Walmart. |

### Credential store entries (Windows credential vault through `CredentialStore`)

| Key | Owner | Written by | Read by |
|---|---|---|---|
| `retailer_password_key(<retailer>)` (service `quicken_helper/retailer/<retailer>`, label `password`) | child 1 | `orders.sync.set_login` through `set_retailer_password`; deleted by `orders.sync.clear_login` | `orders.sync.login_secret` (main process only) |
| `CredentialKey("quicken_helper/retailer/<retailer>", "username")` | this feature | `orders.sync.set_login`; deleted by `orders.sync.clear_login` | `orders.sync.login_secret` (main process only) |

### Fixed limits (constants, not settings)

| Limit | Value | Violation |
|---|---|---|
| Pasted receipt text | 1,048,576 characters | -32602, reason `too_large` |
| PDF size, decoded | 8 MiB (8,388,608 bytes) | -32602, reason `too_large` |
| PDF size, encoded | 11,184,812 base64 characters, checked before decoding | -32602, reason `too_large` |
| Captures per submission | 1 to 200 | -32602; main process: `error(capture_limit_exceeded)` |
| Capture body | 4 MiB of characters | -32602; main process: `error(capture_limit_exceeded)` |
| Receipt interpretations | 256 combinations | flag `too_many_interpretations` |
| Shape report entries | 200 | the list is truncated |
| Not-imported entries in a submit result and in the sync-history row | 200 | the list is truncated; `orders_not_imported` counts every entry |

### Outputs

- Orders, items, and charges stored through the child 3 import service; no review flag is stored.
- Not-imported entries (D14) in the submit result, the receipt result, and the sync-history row.
- One sync-history row per retailer (section `## Data & State`).
- Log lines that hold identifiers, counts, reason codes, and the value-free shape report. Capture
  bodies, receipt text, PDF bytes, user names, and passwords are never logged at any level, in
  Python or TypeScript.

### Compatibility

`protocol_version` stays `1.0`. No existing method, schema, example, channel, or bridge member
changes its shape. The handshake `methods` list grows by this feature's method names.

## API / CLI Surface

No CLI is added. All methods follow E12 and the existing D3 and D4 conventions.

### Sidecar methods

Common error codes: -32602 `invalid_params` with `data = {"param", "reason"}`; -32004
`input_parse_error`; -32002 `invalid_state` when storage or the credential store is unavailable;
-32007 `busy` from the existing busy gate; -32601 from the main-process allowlist when the renderer
names a main-only method.

| Method | Caller | Kind | Params | Result |
|---|---|---|---|---|
| `orders.sync.submit` | main process only | long-running | `retailer`; `captured_at` (date-time string from the injected clock); `captures` (list of `{kind: "json" \| "html", rule: string, body: string}`) | `TaskRef`; `finished_result`: `retailer`, `orders_parsed`, `orders_created`, `orders_updated`, `orders_unchanged`, `orders_before_start_date`, `orders_not_imported` (non-negative integers), and `not_imported` (list of at most 200 not-imported entries, D14) |
| `orders.sync.status` | renderer and main process | synchronous | none | `retailers`: one entry per retailer with `retailer`, `last_success_at` (date-time or null), `last_result` (the counts and the `not_imported` list of the last successful submission, or null), `last_error` (`{code, reason, rule}` or null), `sync_start_date`, `store_password`, `login_stored` |
| `orders.sync.login_secret` | main process only | synchronous | `retailer` | `{enabled: false}` or `{enabled: true, username, password}` |
| `orders.sync.set_login` | renderer | synchronous | `retailer`, `username` (1 to 256 characters), `password` (1 to 1024 characters) | `{stored: true}`; sets `retailers.<retailer>.store_password` to `true`, then stores both values |
| `orders.sync.clear_login` | renderer | synchronous | `retailer` | `{cleared: true}`; sets `retailers.<retailer>.store_password` to `false` (the child 1 policy deletes the password), deletes the user name, and succeeds when nothing is stored |
| `orders.receipts.import` | renderer | long-running | `source`: `{kind: "text", text}` or `{kind: "pdf_base64", data}`; optional `merchant` (1 to 200 characters); optional `purchase_date` (`YYYY-MM-DD`) | `TaskRef`; `finished_result`: `status` (`imported`, `not_imported`), `stored` (boolean), `flags` (list), `order_identifier` (string or null), `line_count`, `item_count`, `lines` (list of `{number, text, kind}`), `not_imported` (one not-imported entry, or null when stored) |

`login_stored` is true only when both the password and the user name are stored.
`orders.sync.login_secret` returns `{enabled: true, ...}` only when `store_password` is true and
both values are stored.

Method-specific errors:

| Method | Condition | Error |
|---|---|---|
| `orders.sync.submit` | Unknown retailer, bad `kind`, limits of D12, malformed `captured_at` | -32602 |
| `orders.sync.submit` | Any capture has an unknown shape | task fails with -32004, `data = {"retailer", "reason": "unknown_shape", "rule"}`; nothing imported |
| `orders.sync.submit` | Unknown `rule` for the retailer | task fails with -32004, `data.reason = "unknown_rule"`; nothing imported |
| `orders.sync.login_secret` | Opt-in enabled and no stored password | `{enabled: false}` |
| `orders.receipts.import` | Text or PDF above its cap; `data` is not strict base64; malformed `purchase_date` | -32602 |
| `orders.receipts.import` | PDF is encrypted; has no text layer; cannot be parsed | task fails with -32004, `data.reason` = `encrypted_pdf`, `no_text_layer`, or `invalid_pdf` |
| every method | Storage or credential store unavailable | -32002 |

Progress notifications of `orders.sync.submit` hold only enumerated values and counts, and its
`finished` payload holds the retailer identifier, counts, and the not-imported report (D14),
because the notification forwarder can deliver them to the renderer (D9).

A synthetic not-imported entry (the stated subtotal does not equal the item line totals):

```json
{"order_identifier": "SYN-ORDER-0002", "reason": "items_subtotal", "flags": [],
 "stated": {"subtotal": "9.00", "tax": "0.50", "shipping": "0.00", "fees": null,
            "discounts": null, "total": "9.50"}}
```

### Synthetic examples (illustrative; the committed examples live under `examples/`)

```json
{"jsonrpc": "2.0", "id": 41, "method": "orders.receipts.import",
 "params": {"source": {"kind": "text",
   "text": "EXAMPLE MARKET\n2026-01-15\nExample Widget 6 PK 4.00\nSUBTOTAL 4.00\nTAX 0.25\nTOTAL 4.25"}}}
```

```json
{"status": "imported", "stored": true, "flags": [], "order_identifier": "receipt-0000000000000000",
 "line_count": 6, "item_count": 1, "not_imported": null,
 "lines": [{"number": 1, "text": "EXAMPLE MARKET", "kind": "other"},
           {"number": 3, "text": "Example Widget 6 PK 4.00", "kind": "item"}]}
```

(The second block is abbreviated; the committed example lists every line.)

### Contract files

For each added method: `contracts/sidecar-protocol/v1/methods/<method>.schema.json` with `$defs`
`params`, `result`, `request`, `response`, and, for a long-running method, `finished_result` and
`finished`; and `contracts/sidecar-protocol/v1/examples/<method>.request.json`,
`<method>.response.json`, and, for a long-running method, `<method>.finished.json`. Examples are
synthetic (for example order identifier `SYN-ORDER-0001`, description `Example Widget 6 PK`,
merchant `EXAMPLE MARKET`, user name `synthetic-user`, password `synthetic-password`).

Contract tests on both sides are extended: `tests/sidecar/test_sidecar_contract.py`,
`tests/sidecar/sidecar_harness.py` (`D3_METHODS`, `drive_all_methods`),
`tests/sidecar/test_sidecar_dispatcher.py`, `tests/desktop/contracts/protocol-v1.contract.test.ts`,
`tests/desktop/shared/protocol/v1-methods.test.ts`, and `tests/desktop/shared/ipc/channels.test.ts`.
The literal counts in these tests are set to the values read from the tree at execution time,
because sibling children edit the same literals; no absolute count is fixed by this spec.

### Main-only method set

The prefix rule in `desktop/shared/ipc/channels.ts` is replaced by an explicit main-only set: every
`system.` method, `orders.sync.submit`, and `orders.sync.login_secret`. The renderer allowlist is
every method name outside that set. The sidecar cannot tell callers apart; the main-process
allowlist is the control.

### Renderer-to-main sync control (no sidecar involvement)

| Channel | Direction | Payload | Reply |
|---|---|---|---|
| `quicken-helper:retailer-sync` | renderer to main | `{action, retailer}`; `action` is `start`, `cancel`, `show_window`, or `get_status`; `retailer` is `target` or `walmart` | `InvokeOutcome` holding the retailer's current status after the command is applied |
| `quicken-helper:retailer-sync-status` | main to renderer | the status object of `## Sync State Machine` | none |

Bridge members added to `window.quickenHelper`: `retailerSync(command)` and
`onRetailerSyncStatus(listener)`, with shape guards in `createBridge` that drop malformed payloads.

## Sync State Machine

Location: `desktop/shared/retailer-sync/sync-state.ts`. The reducer is a pure function
`(state, event) -> { state, effects }` with no Electron, timer, or clock access. The controller
in `desktop/main` executes the effects through ports.

### States (status object sent to the renderer: `{ retailer, state, ...fields }`)

| State | Fields | Window |
|---|---|---|
| `idle` | `lastOutcome` (`none`, `succeeded`, `cancelled`), `lastSyncedAt` (date-time or null), `ordersImported` (integer or null) | hidden |
| `syncing` | `origin` (`startup`, `user`), `phase` (`navigating`, `capturing`, `submitting`, `waiting_for_sidecar`), `captureCount` | hidden |
| `login_required` | `origin`, `windowVisible`, `fillOffered`, `fillAttempted` | per `windowVisible` |
| `challenge_shown` | `origin`, `windowVisible` | per `windowVisible` |
| `error` | `reason` (`no_expected_payload`, `unknown_shape`, `debugger_detached`, `navigation_blocked`, `load_failed`, `sidecar_unavailable`, `window_closed`, `capture_limit_exceeded`) | hidden |

The initial state is `idle` with `lastOutcome: none`. The state name `challenge_shown` is kept for
a start-up sync whose window is not yet visible (D2); `windowVisible` states whether the page is on
screen.

### Events

`sync_requested(origin)`, `page_classified(kind)` with `kind` in `order_history`, `login`,
`challenge`, `unknown`, `capture_accepted`, `capture_limit_exceeded`, `page_settled(hasNext)`,
`settle_timeout`, `submit_started`, `submit_busy`, `submit_succeeded(result, at)`,
`submit_failed(reason)`, `debugger_detached`, `load_failed`, `navigation_blocked`, `window_closed`,
`cancel_requested`, `show_window_requested`.

### Effects

`load_url`, `show_window`, `hide_window`, `fill_login`, `submit`, `publish_status`. Every
transition that changes the state emits `publish_status`.

### Transitions

Any pair of state and event that is not listed leaves the state unchanged and emits no effect.

| From | Event | To | Effects besides `publish_status` |
|---|---|---|---|
| `idle`, `error` | `sync_requested(origin)` | `syncing(origin, navigating, captureCount 0)` | `load_url` (start URL) |
| `syncing` | `page_classified(order_history)` | `syncing(capturing)` | none |
| `syncing` | `page_classified(login)` | `login_required(windowVisible = origin is user, fillAttempted = windowVisible and fillOffered)` | `show_window` when origin is `user`; `fill_login` when `fillAttempted` becomes true |
| `syncing` | `page_classified(challenge)` or `page_classified(unknown)` | `challenge_shown(windowVisible = origin is user)` | `show_window` when origin is `user` |
| `syncing` | `capture_accepted` | `syncing`, `captureCount` plus 1 | none |
| `syncing` | `capture_limit_exceeded` | `error(capture_limit_exceeded)` | none |
| `syncing` | `page_settled(hasNext true)` | `syncing(navigating)` | `load_url` (next URL) |
| `syncing` | `page_settled(hasNext false)` or `settle_timeout`, `captureCount` at least 1 | `syncing(submitting)` | `submit` |
| `syncing` | `page_settled(hasNext false)` or `settle_timeout`, `captureCount` 0 | `error(no_expected_payload)` | none |
| `syncing` | `submit_busy` | `syncing(waiting_for_sidecar)` | none (the controller retries through `Timers`) |
| `syncing` | `submit_started` | `syncing(submitting)` | none |
| `syncing` | `submit_succeeded(result, at)` | `idle(succeeded, lastSyncedAt = at, ordersImported = created plus updated)` | none |
| `syncing` | `submit_failed(reason)` | `error(reason)`; `reason` is `unknown_shape` for -32004 and `sidecar_unavailable` otherwise | none |
| `syncing` | `navigation_blocked` | `error(navigation_blocked)` | none |
| `syncing` | `window_closed` | `error(window_closed)` | none |
| `syncing`, paused | `debugger_detached` | `error(debugger_detached)` | `hide_window` |
| `syncing`, paused | `load_failed` | `error(load_failed)` | `hide_window` |
| `syncing`, paused | `cancel_requested` | `idle(cancelled)` | `hide_window` |
| paused | `page_classified(order_history)` | `syncing(capturing)`, `origin` kept | `hide_window` |
| `login_required` | `page_classified(challenge)` or `page_classified(unknown)` | `challenge_shown`, `windowVisible` kept | none |
| `challenge_shown` | `page_classified(login)` | `login_required(windowVisible kept, fillAttempted = windowVisible and fillOffered)` | `fill_login` when `fillAttempted` becomes true |
| paused, `windowVisible` false | `show_window_requested` | same state, `windowVisible` true; in `login_required` with `fillOffered`, `fillAttempted` true | `show_window`; `fill_login` when `fillAttempted` becomes true |
| paused | `window_closed` | `idle(cancelled)` | none |

Paused states have no timeout. `navigation_blocked` in a paused state blocks the navigation and
leaves the state unchanged.

### Page classification

`classifyPage(input, profile)` in `desktop/main/retailers/page-classifier.ts` is pure. Precedence is
challenge, then login, then order history, then unknown.

| Signal | Result |
|---|---|
| URL path matches a challenge pattern | `challenge` |
| Main document or a capture-rule response has status 403 or 429 | `challenge` |
| URL path matches a login pattern, or a capture-rule response has status 401 | `login` |
| URL matches an order-history pattern | `order_history` |
| Host is in the allowlist and no pattern matches | `unknown` |

### Controller rules

- `submit_busy` (-32007) is retried through the injected `Timers` at a fixed interval up to a fixed
  attempt limit; exhaustion raises `submit_failed(sidecar_unavailable)`.
- `fill_login` requests `orders.sync.login_secret`, re-checks the state and URL preconditions after
  the reply, and discards the secret without inserting anything when a precondition no longer
  holds. The secret is held in a local variable only.
- `show_window` from the renderer in a state that is not paused leaves the state unchanged.

## Retailer Payload Parsing Rules

Applies to `quicken_helper/orders/adapters/target/` and `quicken_helper/orders/adapters/walmart/`.
Payload key names are implementation-time assumptions (D5) and are held in one mapping module per
retailer.

- P1 Decode: `json.loads(body, parse_float=Decimal)`. For an `html` capture, a single embedded JSON
  block is extracted by a fixed marker; zero or several matches is an unknown shape.
- P2 Strict readers: a missing required key, a wrong JSON type, a non-finite or non-decimal amount,
  an unknown enumerated status, or an unparseable date raises `UnknownShapeError(path, expected,
  found_type)`. Unknown extra keys are ignored.
- P3 Arithmetic per order: each parsed order is constructed as an `Order`, whose construction runs
  the child 3 checks in exact `Decimal`. An order that fails a check is not stored and becomes a
  not-imported entry with the failed check as its reason and the stated amounts of P8 (D14); the
  other orders of the submission are imported. No amount is repaired.
- P4 Parse first: every capture of a submission is parsed, and every order constructed, before
  the import service is called. One `UnknownShapeError` fails the task and the import service is
  not called. The import service then writes each order in its own transaction.
- P5 Shape report: a list of `{path, type}` entries with JSON type names and no values. A key that
  contains a digit is rendered as `<key>`. The report is logged at warning level and stored in the
  sync-history row; it is not part of any protocol message (D9).
- P6 Orders dated before the sync start date are skipped by the import service (its `sync_start`
  is `orders.sync_start_date`, read when the task starts) and counted in
  `orders_before_start_date`.
- P7 The order identifier and retailer of each parsed order are passed unchanged to the import
  service, so a repeated submission of the same captures creates no additional order.
- P8 Amount mapping per order (D15), with every key name in the retailer's `keys.py`:

  | `Order` field | Source |
  |---|---|
  | `items` | One `OrderItem` per payload item line: `description`, `quantity`, `unit_price` (or `None` when absent), `line_total`, `item_tax` (or `None`). |
  | `subtotal` | The payload's stated subtotal, or `None` when absent. |
  | `tax` | The payload's stated tax, or `None` when absent. |
  | `shipping` | The payload's stated shipping or delivery charge, or `None` when absent. |
  | `fees` | The sum of every present fee-type amount: service fee, bag fee, bottle deposit, and tip (driver tip included). `None` when every fee-type key is absent. |
  | `discounts` | The sum of every present discount or promotion amount, as a non-negative value. `None` when every discount key is absent. |
  | `total` | The payload's stated total, or `None` when absent. |
  | `charges` | One `OrderCharge` per payment in the payload, with `charges_complete` true; a payload with no payment list gives no charge and `charges_complete` false. |

  Under this mapping, `items_subtotal` compares the item line totals with the stated subtotal and
  `order_total` compares `subtotal + tax + shipping + fees - discounts` with the stated total; a
  legitimate order whose tips, bag fees, and deposits are in its stated total therefore
  reconciles. The not-imported entry states these same six field values.

## Receipt Parsing Rules

Applies to `quicken_helper/orders/adapters/receipts/`. Every amount is `decimal.Decimal` built from
the matched text; `float` is not used in the package.

### R1 Lines (lossless)

- The input is newline-normalized: `\r\n` and a lone `\r` become `\n`. No other character is
  changed.
- The normalized text is split on `\n` only. Each part becomes `ReceiptLine(number, text)`;
  `number` starts at 1 and increases by 1; `text` is unchanged (no trimming, no case change).
- Invariant: joining the `text` values with `\n` equals the normalized input. Classification adds
  a `kind` and never removes, merges, or reorders a line.

### R2 Amount token

An amount token is the match of
`(-)?\$?(\d{1,3}(,\d{3})+|\d+)\.(\d{2})(-)?` at the end of the line, after optional trailing
whitespace, preceded by whitespace or the start of the line. A leading or a trailing `-` makes the
amount negative; both together is not a token. Commas are removed before conversion.

### R3 Line kinds

The text before the amount token is matched case-insensitively on whole words, in this order; the
earliest match decides the kind:

| Order | Kind | Rule |
|---|---|---|
| 1 | `quantity_detail` | The whole line, trimmed, is a standalone count marker (R4). Checked before the amount token is applied. |
| 2 | `other` | The line has no amount token. |
| 3 | `subtotal` | `SUBTOTAL`, `SUB TOTAL`, or `SUB-TOTAL` |
| 4 | `deposit` | `DEPOSIT`, `BOTTLE DEP`, `CRV`, or `REDEMPTION` |
| 5 | `tax` | `TAX` |
| 6 | `tip` | `TIP` or `GRATUITY` |
| 7 | `fee` | `FEE`, `SURCHARGE`, `DELIVERY`, or `SHIPPING` |
| 8 | `total` | `TOTAL` |
| 9 | `payment` | `CASH`, `CHANGE`, `VISA`, `MASTERCARD`, `DEBIT`, `CREDIT`, `TENDER`, `PAYMENT`, or `BALANCE` |
| 10 | `discount` | `DISCOUNT`, `COUPON`, or `SAVINGS`; or the amount is negative |
| 11 | `item` | Any other line with a non-negative amount token |

### R4 Quantity markers

- Count markers: `<n> @ <price>`, `<n> x <price>`, `<n> for <price>` (group price), and `QTY <n>`,
  with integer `n` of at least 1. A marker is inline (inside an item line before its amount token)
  or standalone (a whole line).
- Pack markers `<n> PK`, `<n> CT`, and `PACK OF <n>` describe the product. They stay in the
  description and never change the quantity.
- Line identity, in exact `Decimal`: for `@` and `x`, `n` times the price equals the item's line
  total; for `for`, the group price equals the line total and the line total divided by `n` is
  exact to two decimal places; for `QTY`, the line total divided by `n` is exact to two decimal
  places (D11).
- A count is accepted only when the line identity holds and the receipt reconciles (R5) under the
  interpretation that contains it. The accepted item has quantity `n`, unit price equal to the line
  total divided by `n`, and the printed line total.
- A marker whose quantity has a decimal point (a weighed line) is never a count: the item keeps
  quantity 1 and its printed line total, and the weight stays in the description.
- In every other case the item has quantity 1 and unit price equal to the printed line total.

### R5 Interpretations and reconciliation

Alternatives that form the candidate interpretations:

- a standalone marker attaches to the item line directly above it or directly below it;
- a line with a discount keyword and a non-negative amount is a discount or an item;
- all deposit lines are inside the stated subtotal, or all are outside it;
- when several `subtotal` lines or several `total` lines exist, each is a candidate for the stated
  value.

Enumeration order is deterministic (line order, first alternative first). More than 256
combinations gives the flag `too_many_interpretations` and no interpretation is evaluated.

Checks, in exact `Decimal` equality with no tolerance:

- Subtotal check: sum of item line totals, minus the sum of discount amounts, plus deposit amounts
  when deposits are inside the subtotal, equals the stated subtotal.
- Total check: stated subtotal plus the sums of tax lines, fee lines, and tip lines, plus deposit
  amounts when deposits are outside the subtotal, equals the stated total.

Outcome:

| Condition | Result |
|---|---|
| No `subtotal` line | flag `subtotal_missing` |
| No `total` line | flag `total_missing` |
| No interpretation passes both checks | flag `unreconciled` |
| A single interpretation passes, or every passing interpretation has the same items, quantities, and amounts | accepted; the earliest passing interpretation is used |
| Passing interpretations differ in any item, quantity, or amount | flag `ambiguous` |

A receipt with any flag carries no accepted count: every item has quantity 1 and its printed line
total. Flags are reported together when several apply.

### R6 Deposits, tax, fees, tip

- A `deposit` line is its own line in the result and is linked by line number to the nearest
  preceding `item` line; with no preceding item the link is empty. A deposit amount is never added
  to an item's line total.
- The parser result reports the tax as the sum of `tax` lines, the fees as the sum of `fee` lines,
  the tip as the sum of `tip` lines, the deposits as the sum of `deposit` lines, the discounts as
  the sum of the absolute values of `discount` amounts, and the stated subtotal and total. The
  mapping to an `Order` is R9.

### R7 Merchant and purchase date

- Merchant: the `merchant` param, trimmed, when it is not empty; otherwise the trimmed text of the
  earliest line that precedes every `item` line, has kind `other`, and contains a letter; otherwise
  flag `merchant_missing`.
- Purchase date: the `purchase_date` param when present; otherwise the earliest valid calendar date
  found in line order by the patterns `YYYY-MM-DD`, `MM/DD/YYYY`, `MM-DD-YYYY`, and `MM/DD/YY`
  (read as year 20YY, month first); otherwise flag `date_missing`. A pattern match that is not a
  valid calendar date is skipped.

### R8 PDF text

`pdf_text.extract_text(data: bytes) -> str` reads from `io.BytesIO` and holds the only `pypdf`
import in the repository's production code. Page texts are joined with `\n`. An encrypted file
raises `encrypted_pdf`; a file whose extracted text is empty or whitespace only raises
`no_text_layer`; any library parse failure raises `invalid_pdf`. The layout-preserving extraction
mode is used when the pinned `pypdf` release provides it (confirmed at plan time).

### R9 Mapping a receipt to an `Order`

Only a receipt with no flag is mapped (D8). The mapping uses the accepted interpretation of R5, in
which the R5 subtotal check is `items - discounts + inside deposits = stated subtotal` and the R5
total check is `stated subtotal + tax + fees + tips + outside deposits = stated total`. The child 3
checks are `items_subtotal` (sum of item `line_total` equals `subtotal`) and `order_total`
(`subtotal + tax + shipping + fees - discounts` equals `total`). A receipt lists every line, so a
kind with no line sums to zero, which is the value R5 used.

| `Order` field | Value |
|---|---|
| `retailer` | The R7 merchant. |
| `order_id` | `receipt-` and 16 hexadecimal digits (D10). |
| `order_date` | The R7 purchase date. |
| `items` | One `OrderItem` per `item` line with the R4 quantity, unit price, and printed line total, and `item_tax` `None`. When the deposits are inside the stated subtotal, one further `OrderItem` per `deposit` line: quantity 1, unit price and line total equal to the deposit amount, description `<deposit line text> (deposit for line <n>)`, where `n` is the R6 linked line (or `(deposit)` when the link is empty). |
| `subtotal` | The sum of the mapped item line totals. R5 proves this equals the stated subtotal plus the discounts, so it equals the stated subtotal when the receipt has no discount line. |
| `tax` | The sum of `tax` lines. |
| `shipping` | `Decimal("0")`; shipping and delivery lines are `fee` lines (R3). |
| `fees` | The sum of `fee` lines and `tip` lines, plus the deposits when they are outside the stated subtotal. |
| `discounts` | The sum of the absolute values of `discount` amounts. |
| `total` | The stated total. |
| `charges` | One `OrderCharge` with the stated total and the purchase date; `charges_complete` true. |

Worked check with the story receipt of `user-story.md` (deposits outside the subtotal): items
`4.00` and `2.00` give `subtotal` `6.00`, equal to the stated subtotal; `6.00 + 0.25 + 0 + 0.10 - 0`
gives `6.35`, the stated total. A mapped order that still fails a construction check (for example
a stated total of `0.00`, which fails `positivity` on the charge) is not stored and is reported
with that check as its reason.

The stated amounts of a receipt's not-imported entry are: `subtotal` and `total`, the amount of the
earliest `subtotal` and `total` line (null when the receipt has none); `tax`, the sum of `tax`
lines; `fees`, the sum of `fee` and `tip` lines; `discounts`, the sum of the absolute discount
amounts; `shipping`, null. Deposit lines appear in the returned line list.

## Electron Security

Rules of the existing shell stay in force and unchanged: `contextIsolation: true`,
`nodeIntegration: false`, `sandbox: true`, `webSecurity: true` and the CSP of the main window; the
navigation guard and `denyWindowOpen` of the main window; `isTrustedSender` as the first check of
every IPC handler; the method allowlist gate of `CHANNEL_INVOKE`.

Rules added for retailer windows and the new channels:

- S1 Retailer window options come from a pure builder: no `preload` key, `contextIsolation: true`,
  `nodeIntegration: false`, `sandbox: true`, `webSecurity: true`, `devTools: false`, `show: false`,
  and `session` set to the retailer partition.
- S2 Each retailer session has a permission request handler and a permission check handler that
  deny every permission.
- S3 `setWindowOpenHandler` on a retailer window returns deny.
- S4 A `will-navigate` and `will-redirect` guard allows only `https:` URLs whose host, parsed with
  the WHATWG `URL` class, is in the profile host allowlist.
- S5 A retailer `webContents` is never a trusted IPC sender. The handler of
  `quicken-helper:retailer-sync` calls `isTrustedSender` first, then checks `action` and `retailer`
  against literal sets, and calls no controller when a check fails.
- S6 The renderer receives no retailer content other than the not-imported entries of D14 in the
  `orders.sync.status` result. The status object holds only the enumerated fields of
  `## Sync State Machine`. Capture bodies travel from the main process to the sidecar only.
- S7 Electron values (`session.fromPartition`, `new BrowserWindow`, `webContents.debugger`) are
  created in `desktop/main/index.ts` only and passed to logic modules as type-only ports, as
  `.dependency-cruiser.cjs` requires.
- S8 The CSP of the main window is not relaxed. Retailer windows load remote pages under the
  retailer's own policy and are isolated by S1 to S5.
- S9 The locator script of the login fill is a constant with no interpolated value, runs in an
  isolated world, and returns only counts and booleans.

## Data & State

- Table `retailer_sync_history` (package `quicken_helper.orders.adapters`, version 1; one
  migration registered by appending one provider to `MIGRATION_PROVIDERS` of
  `quicken_helper/storage/catalog.py`, E2), one row per retailer: `retailer` (key),
  `last_success_at`, the counts of the last successful submission (including
  `orders_not_imported`), `last_not_imported` (JSON text of at most 200 not-imported entries),
  `last_error_code`, `last_error_reason`, `last_error_rule`, `last_error_shape` (JSON text of the
  value-free shape report), `updated_at`. The only amounts in the table are the stated amounts of
  the not-imported entries; the only other retailer content is the shape report.
- The migration provider lives in `quicken_helper/orders/adapters/sync_history_migrations.py`,
  which imports only the storage migration primitives, so the catalog does not import the
  adapters or `pypdf`. Repository class `SyncHistoryRepository` in
  `quicken_helper/orders/adapters/sync_history.py` owns the table. A successful submission writes
  `last_success_at` from `captured_at`, the counts, and the not-imported entries, and clears the
  error columns; a failed submission writes the error columns and leaves the other columns
  unchanged.
- Orders, items, and charges are stored only through the child 3 import service. No review flag
  is stored, and an order that is not imported is stored nowhere except as its entry in the
  sync-history row.
- The live sync state exists only in the main process and is not persisted. After a restart every
  retailer is `idle` with `lastOutcome: none`.
- Retailer cookies live in the Electron persistent partitions inside the Electron user-data
  directory, outside the repository.
- Amounts are `decimal.Decimal` in Python and decimal strings across the protocol. The only
  amounts in this feature's results are the stated amounts of not-imported entries.
- No backfill is needed. The migration creates one empty table.

## Constraints & Risks

Constraints:

- Privacy (binding owner rule): every fixture, example, test value, and evidence file is synthetic
  and visibly invented. No capture from a real account, no real receipt, and no real retailer host
  name in a fixture request is committed. Fixture hosts use the reserved `.invalid` or `.example`
  names. The `Privacy scan` CI job stays green.
- Coverage: line coverage of at least 85% and branch coverage of at least 75% for every production
  file this feature adds or modifies, in Python and TypeScript (`CLAUDE.md`). No production file is
  excluded from measurement.
- Tests use no temporary file, no real wait, no network, and no retailer account. PDF test input is
  built in memory or read from one small synthetic binary fixture.
- File size: new logic goes into new modules; no file passes 800 lines, and the split listed in
  `## Implementation Strategy` keeps files below the 500-line guidance tier.
- Layer rules D6 and D7 and `.dependency-cruiser.cjs` apply unchanged.

Risks:

| # | Risk | Handling |
|---|---|---|
| K1 (high) | Retailer URLs, capture rules, login and challenge patterns, and payload key names cannot be verified in development or CI (D5). The first real sync may end in `error(no_expected_payload)` or `error(unknown_shape)`. | Fail closed; value-free shape report in the local log and sync-history row; profile and key mapping are isolated in one module each for a follow-up change. Not an acceptance criterion. |
| K2 | Retailer terms of use may restrict automated access to account pages. | Owner decision. The design loads pages in the user's own session and reads only responses the page requested. |
| K3 | The repository has no `LICENSE` file (D6). `pypdf` is BSD-3-Clause, which carries a notice obligation for a distributed build. | Recorded for the owner; no licence or notice file is added by this feature. |
| K4 | Children 3, 4, 5, 6, and 8 edit the same protocol files and literal counts. | Counts are read from the tree at execution time; one phase owns every protocol file of this feature. |
| K5 | The debugger detaches when DevTools opens. | `devTools: false` on retailer windows (S1); `debugger_detached` is an error state. |
| K6 | The frozen sidecar may lack a module that `pypdf` imports lazily. | `Desktop packaging smoke` is the evidence; a hidden import is added to `package:sidecar` when needed. |
| K7 | The notification forwarder may deliver main-initiated task notifications to the renderer. | Submit progress and result hold counts and enumerated values only (D9). Confirm the forwarder behavior at plan time. |
| K8 | `JsonRpcClient` and `NdjsonFramer` could log line content on a malformed or oversize line that holds the login secret. | Plan-time check of both drop paths; a log-capture test covers the fill path. |
| K9 | Receipt formats outside the R2 to R4 grammar (for example a tax-code letter after the amount) do not reconcile. | The receipt is flagged and not imported, not guessed; grammar extensions are follow-up work. |
| K10 | Sidecar request logging added by another child could record receipt text, PDF bytes, or a password param. | The handlers log no param value; the plan re-checks request logging on the integration branch. |
| K11 | General-knowledge Electron and `pypdf` facts in the research (`Network.getResponseBody`, `insertText`, `extraction_mode`, in-memory PDF writing) are unconfirmed. | Confirmed at plan time against the pinned versions; a falsified fact is a `premise_falsified` stop. |

Open questions for the owner: whether the shape report should also be shown in the retailer panel
(D9 keeps it out of the renderer); whether a licence file should be added (K3).

## Implementation Strategy

One atomic plan with a `## Size Justification` (D7), in the phases of research section 7. Names of
upstream-dependent files follow `## Upstream Contract Assumptions`.

### Python: `quicken_helper/orders/adapters/receipts/` (new)

`__init__.py`, `lines.py` (R1, R3), `amounts.py` (R2), `quantities.py` (R4), `reconcile.py` (R5),
`parser.py` (orchestration, result type, R6, R7), `pdf_text.py` (R8), `adapter.py`
(`OrderSourceAdapter` implementation, D10, R9).

### Python: retailer adapters (new)

`quicken_helper/orders/adapters/not_imported.py` (D14: the stated amounts, the not-imported
entry, and the helper that constructs an `Order` or returns an entry),
`quicken_helper/orders/adapters/strict_readers.py` (P2), `shape_report.py` (P5),
`sync_history.py` (`SyncHistoryRepository`), `sync_history_migrations.py` (migration provider),
`target/__init__.py`, `target/keys.py`, `target/parser.py`, `target/adapter.py`,
`walmart/__init__.py`, `walmart/keys.py`, `walmart/parser.py`, `walmart/adapter.py`.

### Python: sidecar

- New: `quicken_helper/sidecar/order_sync_handlers.py`, `receipt_handlers.py`,
  `order_sync_payloads.py` (param readers, so that `payloads.py` stays unchanged),
  `order_sync_login.py` (the user-name key of D3 and the store, clear, and read steps).
- Modified: `dispatcher.py` (handler tables merged), `context.py` (`SidecarServices` gains the
  injected credential store and sync-history repository factories, each with a production
  default; the import service is built from the existing `orders_backend` and `read_settings`).

### Python: storage (child 1, one edit)

- Modified: `quicken_helper/storage/catalog.py` (`MIGRATION_PROVIDERS` gains the
  `sync_history_migrations.register` provider).

### Contracts (new data files)

Schemas and examples for each added method under `contracts/sidecar-protocol/v1/methods/` and
`contracts/sidecar-protocol/v1/examples/`.

### TypeScript: `desktop/shared`

- New: `retailer-sync/sync-state.ts` (states, events, effects, reducer),
  `retailer-sync/sync-command.ts` (command and status types and guards).
- Modified: `protocol/v1-methods.ts` (method map), `ipc/channels.ts` (main-only set, two channels),
  `ipc/bridge-api.ts` (two members).

### TypeScript: `desktop/main`

- New under `retailers/`: `target-profile.ts`, `walmart-profile.ts`, `retailer-profile.ts` (type and
  validation), `page-classifier.ts`, `capture-filter.ts`, `debugger-capture.ts`,
  `retailer-window-options.ts` (S1 to S4), `login-fill.ts`, `submit-queue.ts`,
  `sync-controller.ts`, `startup-sync.ts`.
- Modified: `ports.ts` (`DebuggerLike`, `RetailerWebContentsLike`, `RetailerWindowLike`),
  `ipc-handlers.ts` (one handler), `index.ts` (wiring only).

### TypeScript: `desktop/preload`

- Modified: `create-bridge.ts` (two members with shape guards).

### TypeScript: `desktop/renderer/orders/`

- New: `retailer-sync/RetailerSyncPanel.tsx`, `retailer-sync/retailerSyncView.ts`,
  `retailer-sync/useRetailerSync.ts`, `retailer-sync/StoredLoginForm.tsx`,
  `target/TargetSyncPanel.tsx`, `walmart/WalmartSyncPanel.tsx`,
  `receipts/ReceiptImportPanel.tsx`, `receipts/receiptImportState.ts`,
  `receipts/receiptImportParams.ts`.
- Modified: `sources.ts` (one entry per panel).

### Configuration

- `pyproject.toml`: `pypdf` under `[tool.poetry.dependencies]`; `poetry.lock` regenerated.
- `package.json`: a `--hidden-import` argument in `package:sidecar` only if the packaging smoke job
  shows it is needed.
- `jest.config.cjs`: explicit per-file threshold entries for the new TypeScript production files.

### Tests

Mirrored under `tests/orders/adapters/`, `tests/sidecar/`, `tests/desktop/shared/`,
`tests/desktop/main/`, `tests/desktop/preload/`, `tests/desktop/renderer/orders/`, and
`tests/desktop/contracts/`. Property tests (`hypothesis`) cover R1 losslessness, R5 (no accepted
interpretation whose sums differ from the stated values), and P2 (no order returned for an input
that lacks a required key). Timeouts use the fake scheduler; time uses the `Clock` port.

### Logging

Sidecar: one info line per submission with retailer and counts; one warning line with the shape
report on an unknown shape; one info line per receipt import with status, flags, and counts. Main
process: state transitions by retailer and state name. No log line holds a body, receipt text, PDF
bytes, a URL query string, a user name, or a password.

### Rollout

No feature flag. The panels appear in the Orders source registry. A retailer that was never synced
is not started at application start, so the feature has no effect until the user starts a sync or
imports a receipt.

## Acceptance Criteria

Every criterion is verified by a unit test or a contract test with fakes and synthetic input.
Live-site correctness is excluded (D5).

### Session partitions, windows, and triggers

- [ ] `buildRetailerWindowOptions` returns options with no `preload` key, `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, `webSecurity: true`, `devTools: false`, `show: false`, and the session of the given retailer partition.
- [ ] The Target profile names the partition `persist:retailer-target` and the Walmart profile names `persist:retailer-walmart`, and the entry wiring requests each partition from `session.fromPartition` with its profile's name.
- [ ] The permission request handler and the permission check handler installed on a retailer session deny every permission they are asked about.
- [ ] The window-open handler of a retailer window returns a deny action for every URL.
- [ ] The retailer navigation guard allows an `https:` URL whose host is in the profile allowlist and blocks a non-`https:` URL, a host outside the allowlist, and a string that the `URL` class cannot parse.
- [ ] A `start` command from the renderer dispatches `sync_requested` with origin `user` to the named retailer's controller only.
- [ ] After the sidecar first reports `ready`, the start-up routine dispatches `sync_requested` with origin `startup` for each retailer whose `last_success_at` is not null and for no retailer whose `last_success_at` is null.
- [ ] The start-up routine dispatches at most once per application run, including after a sidecar restart, and dispatches nothing when the status call fails.
- [ ] No production module of this feature schedules a sync from a timer: with the fake scheduler advanced while every retailer is `idle`, no `sync_requested` event is dispatched.

### Sync state machine

- [ ] The reducer produces the state and effects listed in the transition table of `## Sync State Machine` for each listed pair of state and event.
- [ ] The reducer returns the unchanged state and an empty effect list for each pair of state and event that the transition table does not list.
- [ ] Every transition that changes the state includes a `publish_status` effect.
- [ ] In `syncing` with origin `user`, `page_classified(login)` yields `login_required` with `windowVisible: true` and a `show_window` effect, and `page_classified(challenge)` or `page_classified(unknown)` yields `challenge_shown` with `windowVisible: true` and a `show_window` effect.
- [ ] In `syncing` with origin `startup`, `page_classified(login)`, `page_classified(challenge)`, and `page_classified(unknown)` yield the matching paused state with `windowVisible: false` and no `show_window` effect.
- [ ] In a paused state with `windowVisible: false`, `show_window_requested` sets `windowVisible: true` and emits `show_window`.
- [ ] In a paused state, `page_classified(order_history)` yields `syncing` and a `hide_window` effect, and no other event moves a paused state to `syncing`.
- [ ] In a paused state the controller issues no `loadURL`, no input event, and no retry, and advancing the fake scheduler by any duration leaves the paused state unchanged.
- [ ] A paused Target controller leaves the Walmart controller's state, window, and submissions unchanged, and the reverse.
- [ ] `settle_timeout` or a final `page_settled` with `captureCount` 0 yields `error(no_expected_payload)`; with `captureCount` of at least 1 it yields phase `submitting` and a `submit` effect.
- [ ] A -32007 reply to `orders.sync.submit` yields phase `waiting_for_sidecar` and a retry through the injected `Timers`; exhaustion of the attempt limit yields `error(sidecar_unavailable)`.
- [ ] A -32004 task failure yields `error(unknown_shape)`, and any other submit failure yields `error(sidecar_unavailable)`.
- [ ] `sync_requested` in `error` starts a new sync, and `cancel_requested` in `syncing` or a paused state yields `idle` with `lastOutcome: cancelled` and a `hide_window` effect.
- [ ] `classifyPage` returns `challenge` for a challenge path pattern and for status 403 or 429, `login` for a login path pattern and for status 401 on a capture-rule response, `order_history` for an order-history pattern, and `unknown` for an allowlisted host with no matching pattern.
- [ ] `classifyPage` returns `challenge` when both a challenge signal and a login signal are present, and `login` when both a login signal and an order-history signal are present.

### Capture

- [ ] The capture filter accepts a response only when host, path pattern, status 200, and MIME type match a capture rule of the profile, and the debugger adapter requests a body only for an accepted response.
- [ ] The envelope built for an accepted response holds `kind`, `rule`, and `body` and holds no URL, header, or cookie value.
- [ ] A body above the per-capture cap, or a capture count above the per-submission cap, raises `capture_limit_exceeded`, yields `error(capture_limit_exceeded)`, and sends no `orders.sync.submit` request.
- [ ] A profile function that reads an order identifier for a URL template rejects a value that does not match `^[A-Za-z0-9-]{1,64}$`, and the rejected value appears in no `load_url` effect.
- [ ] Retailer profiles pass profile validation: every start URL and URL template is `https:` and its host is in the profile's own allowlist.

### Stored login

- [ ] `orders.sync.status` reports `store_password: false` and `login_stored: false` for each retailer when the settings and the fake credential store are empty.
- [ ] `orders.sync.set_login` passes the change `retailers.<retailer>.store_password` `true` to the `update_settings` service for the named retailer only, then writes the password under `retailer_password_key(<retailer>)` and the user name under `CredentialKey("quicken_helper/retailer/<retailer>", "username")` in the `InMemoryCredentialStore`; the other retailer's entries and opt-in are unchanged, and no settings key other than `retailers.<retailer>.store_password` is written.
- [ ] `orders.sync.clear_login` passes the change `retailers.<retailer>.store_password` `false` to the `update_settings` service, leaves neither the password nor the user name stored, and succeeds when nothing is stored.
- [ ] No result of a renderer-callable method contains a stored user name or password: after `set_login`, the results of `orders.sync.status`, `orders.sync.set_login`, and `orders.sync.clear_login` contain neither synthetic value.
- [ ] `orders.sync.login_secret` returns `{enabled: false}` when `store_password` is off or either value is not stored, and returns the stored user name and password when `store_password` is on and both values are stored.
- [ ] The main-only set contains `orders.sync.submit` and `orders.sync.login_secret`, and a `CHANNEL_INVOKE` call naming either method resolves to a -32601 outcome without reaching the sidecar client.
- [ ] The login fill inserts text only when the state is `login_required`, the window is visible, the URL is `https:` on an allowlisted host with a login path, and the locator reports a single visible password input in the main document; with any precondition false, `insertText` is not called.
- [ ] The login fill calls `insertText` with the secret and passes no secret to `executeJavaScript` or `executeJavaScriptInIsolatedWorld`; the locator script text is identical for every secret.
- [ ] The login fill sends no click, key, or submit input, and runs at most once per entry into `login_required`.
- [ ] No fill occurs in `challenge_shown`, and a secret that arrives after the state has left `login_required` is discarded without an `insertText` call.
- [ ] With a log capture attached, the fill path, the submit path, and the stored-login handlers emit no log line that contains the synthetic user name, the synthetic password, or a capture body.

### Retailer adapters and import

- [ ] The Target and Walmart parsers map a synthetic valid capture to `Order`, `OrderItem`, and `OrderCharge` values whose amounts are `Decimal` instances equal to the fixture's decimal strings.
- [ ] An amount that arrives as a JSON number is decoded with `parse_float=Decimal` and equals `Decimal` of its literal text.
- [ ] A missing required key, a wrong JSON type, a non-finite amount, an unknown enumerated status, and an unparseable date each raise `UnknownShapeError` with the key path, the expected type, and the found type; unknown extra keys raise nothing.
- [ ] An `html` capture with zero or with several embedded JSON blocks raises `UnknownShapeError`.
- [ ] When any capture of a submission raises `UnknownShapeError`, the task fails with -32004 and `data` equal to `{"retailer", "reason": "unknown_shape", "rule"}`, and no order of the submission is stored, including the orders of captures that parsed.
- [ ] The shape report lists key paths with JSON type names, contains no value of the synthetic capture, renders a key that contains a digit as `<key>`, and holds at most 200 entries.
- [ ] The shape report appears in the sync-history row and in a warning log line, and in no protocol response, `task.finished` payload, or status object.
- [ ] An order whose item line totals do not sum to the stated subtotal, or whose subtotal, tax, shipping, fees, and discounts do not give the stated total, is not stored: the submit result counts it in `orders_not_imported` and lists one not-imported entry with its order identifier, the reason `items_subtotal` or `order_total`, an empty `flags` list, and its stated amounts as the fixture's decimal strings, and the other orders of the same submission are stored.
- [ ] Orders dated before the sync start date are not stored and are counted in `orders_before_start_date`; the default start date read with empty settings is `2025-01-01`.
- [ ] Submitting the same synthetic captures twice against an in-memory store creates no additional order: the second result reports `orders_created` 0.
- [ ] A successful submission writes `last_success_at` equal to `captured_at`, its counts, and its not-imported entries, and clears the error columns; a failed submission writes the error code, reason, and rule and leaves `last_success_at` unchanged; `orders.sync.status` returns the stored not-imported entries in `last_result`.
- [ ] The Target, Walmart, and receipt adapters satisfy the `OrderSourceAdapter` protocol under Pyright strict mode and a runtime protocol check.
- [ ] A synthetic Target order and a synthetic Walmart order whose stated totals include a tip, a bag fee, and a bottle deposit map those amounts into `Order.fees` per P8, pass every construction check, and are stored; an order whose payload has no fee-type key has `fees` `None`, and no other amount differs from the fixture.

### Receipt parsing

- [ ] For arbitrary input text, joining the parsed line texts with `\n` equals the newline-normalized input, and line numbers are consecutive from 1 (property test).
- [ ] Classification returns the same number of lines, in the same order, with unchanged text.
- [ ] The amount token rule accepts `4.00`, `$4.00`, `-4.00`, `4.00-`, and `1,234.00` at the end of a line and rejects `4.0`, `4.000`, `-4.00-`, and an amount followed by other text.
- [ ] Each kind of the R3 table is assigned to a synthetic line that matches its rule, and a line that matches several rules receives the kind with the lowest order number.
- [ ] A count marker (`<n> @ <price>`, `<n> x <price>`, `<n> for <price>`, `QTY <n>`) yields quantity `n` only when its line identity holds and the receipt reconciles; the accepted item's unit price times `n` equals its printed line total exactly.
- [ ] A count marker whose line identity fails, or whose line total divided by `n` is not exact to two decimal places, yields quantity 1 with the printed line total.
- [ ] Pack markers `<n> PK`, `<n> CT`, and `PACK OF <n>` never change the quantity and remain in the description (for example `Example Widget 6 PK` has quantity 1).
- [ ] A weighed line with a decimal quantity and a per-unit rate has quantity 1 and its printed line total.
- [ ] A receipt whose item, discount, and deposit lines reconcile to the stated subtotal, and whose subtotal, tax, fee, tip, and deposit lines reconcile to the stated total, is returned with status `imported` and no flag.
- [ ] A receipt whose total check differs from the stated total by `0.01` is flagged `unreconciled`.
- [ ] A receipt in which a standalone marker satisfies the line identity for the item above and for the item below is flagged `ambiguous`.
- [ ] Passing interpretations that have the same items, quantities, and amounts produce an accepted receipt with no `ambiguous` flag.
- [ ] A receipt with no `subtotal` line is flagged `subtotal_missing`, a receipt with no `total` line is flagged `total_missing`, and a receipt with more candidate combinations than the cap is flagged `too_many_interpretations`.
- [ ] A flagged receipt returns every line and has quantity 1 with the printed line total on every item.
- [ ] A deposit line (`DEPOSIT`, `BOTTLE DEP`, `CRV`, `REDEMPTION`) is a separate line of kind `deposit` linked to the nearest preceding item line number, and its amount is not included in any item's line total.
- [ ] The mapped order's tax equals the sum of `tax` lines, its fees equal the sum of `fee` and `tip` lines plus the deposits when they are outside the stated subtotal, its discounts equal the sum of the absolute discount amounts, its shipping is `0`, its subtotal equals the sum of its item line totals, and it has a single charge whose amount is the stated total and whose date is the purchase date (R9).
- [ ] A non-empty `merchant` param overrides the receipt header, an absent param uses the earliest qualifying header line, and neither source present gives the flag `merchant_missing`.
- [ ] A `purchase_date` param overrides the receipt text, an absent param uses the earliest valid date in the R7 patterns, an invalid calendar date is skipped, and no date gives the flag `date_missing`.
- [ ] A receipt with any flag (including `merchant_missing` and `date_missing`), or whose mapped order fails a construction check, returns status `not_imported` and `stored: false`, stores no order, and carries one not-imported entry whose reason is `receipt_flagged` with the receipt's flags, or the failed check name with an empty `flags` list, and whose stated amounts are the receipt's stated subtotal, tax, fees, discounts, and total.
- [ ] Importing the same receipt text twice yields the same `order_identifier`, which is `receipt-` followed by 16 hexadecimal digits, and creates no additional order.
- [ ] A source scan of `quicken_helper/orders/adapters/` finds no `float` call or `float` annotation, and every amount field of the parser results is a `Decimal` instance.
- [ ] The story receipt (deposit outside the stated subtotal) and synthetic receipts with a deposit inside the stated subtotal, a bag fee, a tip, and a discount line each map to an `Order` that passes every construction check and is stored; for the story receipt the order has `subtotal` `6.00`, `tax` `0.25`, `fees` `0.10`, `discounts` `0`, and `total` `6.35`.

### Receipt input and PDF

- [ ] `orders.receipts.import` with `kind: "text"` above the text cap returns -32602 with reason `too_large` and starts no task.
- [ ] `orders.receipts.import` with `kind: "pdf_base64"` returns -32602 when `data` is not strict base64 and -32602 with reason `too_large` when the encoded or decoded size is above its cap; the encoded check runs before decoding.
- [ ] `extract_text` returns the text of an in-memory synthetic PDF with a text layer, with page texts joined by `\n`.
- [ ] An encrypted PDF, a PDF with no text layer, and bytes that are not a PDF fail the task with -32004 and reason `encrypted_pdf`, `no_text_layer`, and `invalid_pdf` respectively, and no order is stored.
- [ ] `quicken_helper/orders/adapters/receipts/pdf_text.py` is the only production module that imports `pypdf` (source scan).
- [ ] With a log capture attached, `orders.receipts.import` emits no log line that contains a line of the synthetic receipt text or the base64 data.

### Sidecar protocol and contracts

- [ ] Each added method has a schema file under `contracts/sidecar-protocol/v1/methods/` and the example files its kind requires, and every example validates against its schema on the Python side and the TypeScript side.
- [ ] The handshake `methods` list contains each added method name, and `protocol_version` in the handshake result is `1.0`.
- [ ] Every schema file and example file that existed before this feature is byte-identical after it.
- [ ] `METHOD_NAMES` in `desktop/shared/protocol/v1-methods.ts` equals the set of method schema file names, and `D3_METHODS` equals the dispatcher's method names.
- [ ] The renderer allowlist equals `METHOD_NAMES` minus the main-only set.
- [ ] Dispatcher messages for each added method validate against the method's `request`, `response`, and, where present, `finished` definitions.
- [ ] Each added method returns -32602 with `data.param` and `data.reason` for a missing, mistyped, or out-of-range param.
- [ ] Each added method returns -32002 when its storage or credential-store dependency is unavailable.
- [ ] Progress payloads of `orders.sync.submit` contain only the retailer identifier, enumerated values, and integer counts, and its finished payload contains only those plus the `not_imported` list, whose entries hold only the keys `order_identifier`, `reason`, `flags`, and `stated`.

### IPC, bridge, and renderer isolation

- [ ] The `quicken-helper:retailer-sync` handler calls `isTrustedSender` before reading the payload and calls no controller for an untrusted sender, including a retailer window's `webContents`.
- [ ] The `quicken-helper:retailer-sync` handler resolves to a -32602 outcome and calls no controller when `action` or `retailer` is outside its literal set or the payload is not an object.
- [ ] `createBridge` exposes `retailerSync` and `onRetailerSyncStatus`, forwards only a command that passes the shape guard, and drops a status payload that fails the status guard.
- [ ] The status guard rejects an object with a key outside the fields of its state, so a status that carries a body, URL, or free-text field is not delivered to a listener.
- [ ] Every existing IPC handler still rejects an untrusted sender, and the existing `CHANNEL_INVOKE` gate still returns -32601 for a method outside the renderer allowlist.
- [ ] `npm run lint:arch` rules hold for the new modules: no renderer module imports a Node or Electron module, and no module other than the entry files imports an Electron value (verified by the dependency-cruiser run in the toolchain and by a test that the new main modules import Electron with `import type` only).

### Renderer panels

- [ ] `desktop/renderer/orders/sources.ts` contains one entry each for the Target, Walmart, and receipt panels, and each entry's `Panel` is defined in its own component file.
- [ ] `retailerSyncView` maps each state to its label and actions: `Sync now` in `idle` and `error`; `Show window` in a paused state with `windowVisible: false`; `Cancel` in `syncing` and in a paused state.
- [ ] The retailer panel renders, for each state (`idle`, `syncing`, `login_required`, `challenge_shown`, `error`), the state's label and one sentence of detail, and for `error` a sentence selected by the reason code.
- [ ] The retailer panel shows the last successful sync time, the imported count, and each not-imported entry with its order identifier, reason, and stated amounts from `orders.sync.status`, re-reads that status each time the retailer's state becomes `idle`, and shows a status-unavailable sentence when that call returns -32007.
- [ ] The stored-login form sends `orders.sync.set_login` or `orders.sync.clear_login`, clears its password input after the call resolves, and keeps the password in no component state afterwards.
- [ ] The receipt panel builds `{kind: "text"}` params from the text area and `{kind: "pdf_base64"}` params from a chosen file, rejects a file above the PDF cap before reading it, and includes `merchant` and `purchase_date` only when the fields are not empty.
- [ ] The receipt panel reducer moves through `idle`, `running`, `imported`, `not_imported`, and `failed` from the task result, and the `not_imported` view shows the reason, each flag, the stated amounts, and every numbered line with its kind.

### Privacy and quality

- [ ] Every fixture and example added by this feature uses synthetic values only, and no fixture request names a real retailer host (test over the fixture and example files that every host ends in `.invalid` or `.example`).
- [ ] Every production file added or modified by this feature has line coverage of at least 85% and branch coverage of at least 75% in the coverage output of its language.

## Definition of Done

- [ ] Every acceptance criterion of this file and of `user-story.md` is checked off with evidence
- [ ] Python toolchain passes in one pass (Black, Ruff, Pyright with 0 errors, pytest)
- [ ] TypeScript toolchain passes in one pass (format, lint, typecheck, `lint:arch`, Jest with coverage, `build:renderer`)
- [ ] `pypdf` is listed under `[tool.poetry.dependencies]`, `poetry.lock` is regenerated, and `poetry check --lock` passes
- [ ] The `Desktop packaging smoke` CI job passes on the pull request head with `pypdf` bundled (pending integration CI)
- [ ] The `Privacy scan` CI job passes on the pull request head (pending integration CI)
- [ ] The pull request body states the `pypdf` dependency, its licence, and its reason (E13), and carries no session link
- [ ] The merged child 1 and child 3 interfaces were re-read and every adapted name is recorded in the plan
- [ ] Literal counts in the contract tests equal the values read from the tree at execution time, recorded under `evidence/qa-gates/`
- [ ] The known risk K1 is stated in the pull request body
- [ ] Evidence is written under `.dev/active/0069-target-walmart-sync-receipts/evidence/<kind>/`

## Seeded Test Conditions (from potential)

- [ ] Unit coverage of payload parsers, receipt parser and reconciliation, and the sync state machine with fakes
- [ ] Contract tests for the new sidecar methods on both sides
- [ ] Renderer panel tests for each status
