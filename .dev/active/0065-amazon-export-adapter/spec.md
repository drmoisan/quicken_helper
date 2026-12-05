# amazon-export-adapter — Spec

- **Issue:** #65
- **Parent (optional):** epic all-in-one-helper (#62), child 4, wave 2, complexity C2
- **Owner:** repository owner
- **Last Updated:** 2026-12-05
- **Status:** Draft
- **Version:** 1.1 (owner directive OD-24: per-order import transactions; merged upstream names; amount-to-invariant mapping)
- **Work Mode:** full-feature
- **Research:** `.dev/active/0065-amazon-export-adapter/research/amazon-export-research.md`
- **Epic decisions:** E7 (implements); E6, E14, E2, E3 (consumed from children 1 and 3); E12 (additive sidecar method); E1 (package location). Source: `.dev/epics/all-in-one-helper/epic.md`.

## Overview

Amazon purchases appear in Quicken as single transactions that often cover several items in different categories. The all-in-one helper (epic #62) needs itemized Amazon orders in the retailer-neutral order model (decision E6) so that the matcher can pair each charge with a Quicken transaction and later children can categorize and split it. Amazon publishes the user's order history through its official account-data export ("Request Your Data"), which is the only Amazon source in this epic (decision E7). Session-based Amazon sync is out of scope.

This feature adds the package `quicken_helper/orders/adapters/amazon/` (E1), an `OrderSourceAdapter` implementation that reads the export, validates it, maps it to the E6 model, and imports it through the idempotent import service of child 3. It also adds one sidecar method (E12) and one renderer panel registered in the Orders view source registry (E14).

## Upstream Contract and Dependencies

Children 1 (storage-settings-foundation) and 3 (order-model-matcher) are prepared concurrently and are not merged when this spec is written. At execution time their specs and plans are on the integration branch `epic/all-in-one-helper-integration` under `.dev/active/`. This spec consumes them only as stated by the epic text:

- E6 (child 3): `OrderSourceAdapter`, `Order`, `OrderItem`, `OrderCharge`, refunds linked to the returned item, idempotent upserts keyed by retailer and order identifier, and sync from 2025-01-01 as a setting.
- E3 (child 1): typed settings accessors over a local JSON settings file; the sync start date is one such setting.
- E2 (child 1): repositories on SQLAlchemy Core; unit tests use in-memory SQLite.
- E14 (child 3): `desktop/renderer/orders/sources.ts` source registry.

Children 1 and 3 are now merged into the integration branch. The contract check (`evidence/other/upstream-contract-check.2026-12-05T09-36.md`) records the merged names, which govern this spec:

- `OrderSourceAdapter` (`quicken_helper.orders.adapter`): property `retailer`, method `read(*, progress, cancellation) -> Sequence[Order]`; input is supplied at construction. Wrong-format input raises `OrderSourceError` (a `ValueError` with attribute `detail`).
- Model (`quicken_helper.orders.model`): `Order`, `OrderItem`, `OrderCharge`, `OrderRefund`, frozen and keyword-only; `Order` construction runs the invariants of `quicken_helper.orders.invariants` and raises `OrderInvariantError` (attributes `check`, `detail`). `Order` has no `currency` field and no review-flag collection; `OrderItem` has no product-reference field; a refund always references a returned item by position.
- Import service (`quicken_helper.orders.import_service`): `OrderImportService(repository, *, sync_start)` with `import_from(adapter, *, progress, cancellation) -> ImportSummary` (`read_count`, `inserted_count`, `updated_count`, `unchanged_count`, `skipped_before_start_count`). The service calls `adapter.read`, applies the start-date filter itself, and upserts each order in its own transaction.
- Sync start date: `read_settings().settings.orders.sync_start_date`, with `read_settings` defaulting to `quicken_helper.sidecar.foundation_services.default_read_settings`.

This feature edits no module of the order package `quicken_helper/orders/` outside its new `adapters/amazon/` subpackage and no storage or settings module (owner directive OD-24); its edits to shared files are the additive ones listed in `## Scope`.

## Scope

- New package `quicken_helper/orders/adapters/amazon/` (modules in `## Implementation Strategy`).
- New sidecar handler module `quicken_helper/sidecar/handlers_orders_amazon.py`, one `SidecarServices` field, one merge in `dispatcher.py`, and the contract files for one new method.
- New renderer files under `desktop/renderer/orders/amazon/`, one entry in `desktop/renderer/orders/sources.ts`, and the protocol type additions in `desktop/shared/protocol/v1-methods.ts`.
- Tests mirrored under `tests/orders/adapters/amazon/`, `tests/sidecar/`, `tests/desktop/contracts/`, `tests/desktop/shared/protocol/`, and `tests/desktop/renderer/orders/amazon/`.

## Non-Goals

- No session-based Amazon sync, no Amazon login, no network call, and no automated download of the export (E7). The user requests and downloads the export from Amazon manually.
- No parsing of digital-content orders or cart history; they are classified and listed as ignored (PD-7).
- No currency conversion; non-USD orders are skipped and counted (PD-10 fallback (b)).
- No atomic (all-or-nothing) import: the import uses the per-order transactions of the merged import service unchanged (PD-11, OD-24); the adapter adds no transaction of its own.
- No folder-selection option in the file dialog bridge (PD-3).
- No change to the order model, import service, matcher, or storage owned by children 1 and 3.
- No categorization, split building, or Quicken write-back (children 5, 6, and the held child 9).
- No new runtime dependency.

## Behavior

### Export sources

- The user selects the export as a ZIP archive or as an extracted folder. The Python adapter accepts either through an `ExportSource` seam; the renderer panel offers ZIP selection only (PD-3).
- The adapter treats the export as a set of CSV entries found at any depth, classifies each by header signature (PD-1), and ignores every other entry. A file-name prefix `Retail.OrderHistory` is used only as a tiebreaker. File names are not trusted because they are localized.
- One nested level of ZIP is read from memory, bounded by an entry-count limit and a total-uncompressed-size limit (PD-2). Archive entry names and folder listings are normalized to `/` separators.
- A leading byte-order mark on a file and on each header is removed; headers are compared after whitespace trimming and case-sensitively.
- Entries ignored (digital orders, cart history, unclassifiable CSVs, non-CSV files) are listed in the import result as `ignored_files`.

### Order-history mapping (column by column)

Row grain: one CSV row per ordered line item. Rows are grouped into orders by `Order ID` across all order-history files in the export. Every column named below is an assumption taken from public third-party parsers and an owner-supplied column list; no first-party Amazon documentation was available (research, Source Quality Statement). The header tests pin the assumptions.

| CSV column | Target in the E6 model | Rule |
|---|---|---|
| `Order ID` | `Order` order identifier; retailer is `amazon` | Grouping key. Never altered. |
| `Website` | not stored on the order | Required for header validation; used only for the non-USD diagnostic when `Currency` is a non-USD code. |
| `Order Date` | `Order` order date | ISO 8601 UTC timestamp; the UTC calendar date is used. The earliest `Order Date` among an order's rows is the order date. |
| `Currency` | row filter (PD-10 fallback (b)) | An order with any row whose value is not `USD` is skipped and counted as `skipped_non_usd_count`; amounts are never converted and no currency is stored. |
| `Product Name` | `OrderItem` description | Kept as exported; the sentinel `Not Available` is a value error. |
| `ASIN` | return-linking key only | Held inside the adapter; `OrderItem` has no product-reference field; not stored and not exposed over the sidecar. |
| `Quantity` (alias `Original Quantity`) | `OrderItem` quantity | Positive integer, stored as `Decimal`; otherwise a value error. |
| `Unit Price` | `OrderItem` unit price | `Decimal`; plain decimal, thousands comma accepted inside quotes; the sentinel `Not Available` gives `None`. |
| `Unit Price Tax` | `OrderItem` item tax as `Quantity * Unit Price Tax` | Per-unit tax; the sentinel `Not Available` gives `None`. |
| `Total Owed` (alias `Total Amount`) | `Order` total (sum over the order's rows) and `OrderCharge` amounts | `Decimal`; includes tax, shipping, and discounts (research A4), so it is never an `OrderItem` line total; a sentinel is a value error. |
| `Shipping Charge` | `Order` shipping (sum over rows) | `Decimal`; missing numeric or sentinel treated as `0`. |
| `Total Discounts` | `Order` discounts (sum of absolute values over rows) | `Decimal`; may be negative and quote-wrapped; a discount is always a reduction, so its magnitude is used. |
| `Shipment Item Subtotal`, `Shipment Item Subtotal Tax` | not read | Optional; present only in some header generations (research A2). |
| `Order Status` | row filter | A value containing `cancel` (case-insensitive) excludes the row; the count is reported as `cancelled_row_count`. An order with no remaining row is not imported. |
| `Ship Date` | `OrderCharge` charge date; shipment key | UTC timestamp or the sentinel `Not Available`. |
| `Carrier Name & Tracking Number` | shipment key | Tracking token when not a sentinel. |
| `Payment Instrument Type` | `partial_gift_payment` flag only | Read as an opaque label; the value is never stored with digits, logged, or returned. |
| `Shipping Address`, `Billing Address`, gift columns, `Item Serial Number`, `Purchase Order Number`, other columns | not read | Optional; ignored; never stored, logged, or sent over the sidecar. |

### Amounts against the order-model invariants

The merged invariants of `quicken_helper/orders/invariants.py` use exact `Decimal` equality with zero tolerance and skip a check (recorded in `Order.unverified_checks`) when an operand is `None`. The adapter maps the amounts so that every evaluated check holds by construction, and it never alters an exported amount to satisfy a check:

| Model field | Source | Invariant it satisfies |
|---|---|---|
| `OrderItem.unit_price` | `Unit Price` | positivity (zero allowed, negative rejected) |
| `OrderItem.line_total` | `Quantity * Unit Price`, the pre-tax line amount; `None` when `Unit Price` is a sentinel or the product is not a whole number of cents | `item_line_total` (equal by construction) |
| `OrderItem.item_tax` | `Quantity * Unit Price Tax`; `None` when `Unit Price Tax` is a sentinel | positivity; operand of `refund_item` |
| `Order.subtotal` | sum of `line_total`; `None` when any line total is `None` | `items_subtotal` (equal by construction) |
| `Order.tax` | sum of `item_tax`; `None` when any item tax is `None` | operand of `order_total` |
| `Order.shipping` | sum of `Shipping Charge` | operand of `order_total` |
| `Order.fees` | `Decimal("0")`; the export has no fee column | operand of `order_total` |
| `Order.discounts` | sum of the absolute values of `Total Discounts` | operand of `order_total` |
| `Order.total` | sum of `Total Owed` when `subtotal + tax + shipping + fees - discounts` equals it exactly; otherwise `None` and the order flag `amount_reconciliation` | `order_total` (holds, or unverified) |
| `Order.charges` | per-shipment sums of `Total Owed` (see below) | positivity; a shipment whose sum is zero yields no charge |
| `Order.charges_complete` | always `False`: charges are inferred, not itemized payments (research A4) | `charges_total` stays unverified |

`Total Owed` includes tax, shipping, and discounts, so it cannot be an `OrderItem.line_total` without violating `item_line_total`. An order whose values would still violate an invariant (for example a negative `Unit Price`, a negative `Total Owed` sum for a shipment, or refunds above `line_total + item_tax` of their item) is not altered: the mapper catches the `OrderInvariantError` and raises `ExportOrderError` naming the file, the row number of the order's first row, and the violated check name; the error carries no cell value.

### Per-shipment charges (E6 `OrderCharge`)

1. A shipment key per row is the tracking token of `Carrier Name & Tracking Number` when it is not a sentinel, otherwise the UTC date of `Ship Date` when it is not a sentinel; a row with neither has no shipment.
2. Within one order, the `Total Owed` values of rows sharing a shipment key are summed. Each sum is one `OrderCharge` with `Decimal` amount quantized to cents and a charge date equal to the earliest `Ship Date` date of the group. One order can therefore have several charges. A sum of zero yields no charge; a negative sum is rejected by the positivity check and reported as `ExportOrderError`.
3. Rows with no shipment add items but no charge, and the order carries the flag `unshipped_items`.
4. A `Payment Instrument Type` that names a gift or promotional balance adds the flag `partial_gift_payment`, because the card charge can be lower than the derived amount.
5. Charge and item collections are rebuilt deterministically (stable sort by ship date, then row order), so identical input yields identical stored state.

The charge amounts are derived, not exported; the flags above tell the matcher and the review screen that the derivation is an inference.

### Returns and refunds

- Return and refund files are optional. A CSV is a refund file when it has `Order ID` and a refund-amount column (`Refund Amount` or `Amount Refunded`). It is a return-request file when it has `Order ID`, a return-reason column (`Return Reason Code`, `Return Reason`, or `Reason`), and `ASIN` or a product column. An unclassifiable CSV is ignored and listed.
- A return-request row marks the matching `OrderItem` as returned, matched by `Order ID` plus `ASIN`; when several lines share one ASIN in one order, the first unmarked line in row order is marked per returned quantity.
- A refund row links to the returned item by `Order ID` plus `ASIN` when the file carries an ASIN, otherwise to the order's returned item when exactly one item is marked returned, and becomes an `OrderRefund` with that item position. Otherwise no refund is stored, because the merged model has no order-level refund, and the order is reported with the flag `refund_unlinked`.
- A return or refund row whose order is absent from the imported rows (unknown, wholly cancelled, or skipped as non-USD) is counted as `orphan_refund_count` and is not an error. Orders dated before the start date are filtered by the import service after linking, so their refunds are not orphans.

### Date filter

An order whose UTC order date is before the sync start date setting is skipped and counted as `skipped_before_start_count`. The comparison is inclusive: an order on the start date is imported. The default start date is 2025-01-01 (E3, E6). The filter is applied by the merged import service, which receives the start date as its `sync_start` parameter; the orchestrating function takes the start date as a parameter and constructs the service with it, and the sidecar default reads it as `read_settings().settings.orders.sync_start_date`.

### Failure behavior and ordering

Processing order: the orchestrating function constructs the adapter and calls `OrderImportService.import_from` once. The service calls `adapter.read`, which opens the source, classifies every CSV, validates the headers of every classified file, parses all rows, maps, derives charges, and links returns and refunds, and returns the complete order sequence; the service then filters by start date and upserts each order in its own transaction (PD-11).

Consequences, as decided by owner directive OD-24:

- An export error (layout, header, value, or order error) is raised by `adapter.read`, before the service writes any order, and surfaces unchanged to the caller.
- A failure or cancellation during the service's per-order writes leaves the orders already written saved. The adapter and the handler do not wrap the call in a transaction and do not emulate atomicity; they surface the error or the cancellation unchanged.
- Re-running the same export repairs a partial import: each upsert replaces the order content keyed by retailer and order identifier, so the store ends in the state of one complete import.

Fail-fast conditions, each raising a typed error derived from `AmazonExportError`:

- `ExportLayoutError`: unreadable or corrupt archive, no order-history CSV found, nested ZIP beyond one level or beyond the bounds.
- `ExportHeaderError`: a classified file lacks a required column. The message names the file, lists every missing required column and every header present that is neither required, known-optional, nor an alias, in one message. Unknown extra columns alone are not an error when every required column is present; they are reported as `unrecognized_columns`.
- `ExportValueError`: an unparsable date, amount, or quantity. The error carries file name, column name, and row number; it never carries the cell value.
- `ExportOrderError`: the mapped values of one order violate an order-model invariant (`### Amounts against the order-model invariants`). The error carries the file name, the row number of the order's first row, and the check name; it never carries a cell value.

`AmazonExportError` derives from the merged `OrderSourceError`, so every export error is a wrong-format input error of the adapter contract.

### Progress and cancellation

The adapter receives its progress reporter at construction, because the import service calls `adapter.read` without one. Reading starts with `start(total=<number of classified CSV entries>, label="Reading Amazon export")` and advances by one per file; the orchestrating function passes the same reporter to `import_from`, whose own `start`, `advance`, and `finish` follow. Cancellation is checked by the adapter between files and every fixed number of rows during parsing, and by the import service before each order; a cancellation after the first write leaves earlier orders saved (PD-11).

### Idempotence

Importing the same export twice creates no duplicate orders, items, or charges: the child 3 service upserts by (`amazon`, order identifier) and replaces the order content with the deterministic rebuild above. The same property makes a re-run the repair path for an import that stopped after some orders were written.

## Inputs / Outputs

- Input: a ZIP file path or a folder path (sidecar `path` param); the sync start date from the settings accessor.
- Output of the Python entry point: an import result with counts `orders_imported` (the `inserted_count`, `updated_count`, and `unchanged_count` of `ImportSummary` added), `items_imported`, `charges_imported` (over the orders the service did not skip), `skipped_before_start_count` (from `ImportSummary`), `cancelled_row_count`, `orphan_refund_count`, `skipped_non_usd_count`, and `flagged_order_count`, plus `flags` (each PD-14 token with its order count), `ignored_files`, and `unrecognized_columns` (lists of names). Flags are reported only here, never stored (PD-10 fallback (b)). Names and counts only; no cell values.
- Logging: standard-error log lines carry file names, counts, and error types only. No cell value, address, payment label, or order amount is logged.
- Config keys: the sync start date setting owned by child 1 (default 2025-01-01). This feature adds no setting.
- Compatibility: additive only. No existing sidecar method, schema, or bridge member changes; `protocol_version` stays `1.0`.

## API / CLI Surface

Sidecar method `orders.amazon.import` (E12), long-running, run through `TaskRunner`.

- Params: `{ "path": string }`. Unknown keys are rejected with -32602. A missing or empty `path` is -32602 before any task starts.
- Immediate response: `{ "task_id": string }`. Then zero or more `task.progress` notifications, then one `task.finished`.
- `task.finished.result` on success: the import result of `## Inputs / Outputs`. All counts are integers; no amount crosses the protocol as a binary float.
- Error mapping:

| Condition | Code | Notes |
|---|---|---|
| Invalid or unknown params | -32602 | Before the task starts. |
| Another task is running | -32007 | Existing `busy` rule. |
| `AmazonExportError` | -32004 `input_parse_error` | `data` holds `detail` and, where they apply, `file`, `missing_columns`, `unexpected_columns`, `row`, `check`. No cell value. |
| `OSError` reading the source | -32003 `io_error` | Existing mapping. |
| Cancellation | -32006 `task_cancelled` | Existing mapping. |
| Any other exception | -32603 | Existing mapping; only the exception type name is returned. |

- Contract files: `contracts/sidecar-protocol/v1/methods/orders.amazon.import.schema.json` (with `params`, `result`, `request`, `response`, `finished_result`, and `finished` definitions), examples `orders.amazon.import.request.json`, `.response.json`, and `.finished.json`, and the new name added to `examples/system.handshake.response.json`.
- Python seam: `SidecarServices.import_amazon_export` (production default calls the adapter service), so handler tests use a fake and no file.
- TypeScript: `MethodMap` and `methodNameRecord` entries in `desktop/shared/protocol/v1-methods.ts`; the Ajv contract fixture; the method becomes renderer-callable through the existing allowlist derivation without another allowlist edit.

Renderer: the Amazon import panel lives in `desktop/renderer/orders/amazon/` (component, state reducer, API adapter) and is registered by one entry in `desktop/renderer/orders/sources.ts`. The panel calls `openFile` with the filter `{ name: "Amazon export", extensions: ["zip"] }`, starts `orders.amazon.import`, shows progress, offers cancel, and shows the result counts, flags, ignored files, or the precise error.

## Data & State

- The adapter is stateless. All persistence goes through the child 3 import service; this feature adds no table, no migration, and no repository.
- Invariants: amounts are `Decimal` and never `float`; order identifiers are unchanged from the export; the stored order carries no address and no payment digits; an export error is raised before any write; a failure or cancellation during the per-order writes may leave earlier orders saved, and a re-run of the same export repairs the store (PD-11).
- No cache. Memory is bounded by the export size and the archive bounds.

## Planner Decisions

These record every open detail so that planning and review do not reopen them. None contradicts E1 to E14.

- **PD-1 Header strictness and classification.** The required column set is `Order ID`, `Order Date`, `Product Name`, `ASIN`, `Currency`, `Unit Price`, `Unit Price Tax`, `Shipping Charge`, `Total Discounts`, `Total Owed`, `Quantity`, `Order Status`, `Ship Date`, `Carrier Name & Tracking Number`, `Payment Instrument Type`, and `Website`. The only aliases are `Original Quantity` for `Quantity` and `Total Amount` for `Total Owed`. Every CSV is classified by header signature (order history, refund, return request, digital, unknown). All differences are reported in one message.
- **PD-2 Nested ZIP.** One nested ZIP level is read from memory. Bounds are module constants: at most 1,000 entries and at most 256 MiB total uncompressed size across the outer and inner archives; exceeding either raises `ExportLayoutError`. The values are limits chosen for a personal order history, not derived quantities.
- **PD-3 Folder selection.** The panel accepts ZIP only through the unchanged `openFile` bridge. The Python adapter and the sidecar method accept a folder path, covered by tests with a fake listing and injected filesystem callables. A directory option in the bridge is a separate additive change and is not made here.
- **PD-4 Method name and params.** The method is `orders.amazon.import` with the single param `path`. If child 3 fixes a naming pattern for `orders.*` methods, the plan adopts that pattern and updates the contract files in the same change.
- **PD-5 Error mapping.** As in `## API / CLI Surface`; `AmazonExportError` maps to -32004 and not to -32602, because the params are valid and the input content is not.
- **PD-6 Card digits and addresses.** `Payment Instrument Type` is read to detect gift or promotional text only; the value is neither persisted nor returned. Address columns are never read into any object.
- **PD-7 Digital and cart-history files.** Classified and listed in `ignored_files`; not parsed.
- **PD-8 Order date.** The adapter supplies the UTC order date unchanged and the earliest ship date as the charge date. The adapter does not adjust the E6 match window; keying the window on the charge date and a one-day tolerance before the order date are requests to child 3 and a consumed-contract risk for the matcher, not behavior of this feature.
- **PD-9 Shared TypeScript union.** Decided: `TaskMethod` in `desktop/renderer/merge/useSidecarTask.ts` is still a closed union, so this feature adds exactly one literal, `orders.amazon.import`.
- **PD-10 Currency and review flags in the child 3 model.** Decided: fallback (b). The merged `Order` has no `currency` field and no review-flag collection, so this feature skips non-USD orders, counts them as `skipped_non_usd_count`, and reports all flags only in the import result, never in the store. This is a known gap.
- **PD-11 Import transactions.** Decided by owner directive OD-24: per-order transactions, as merged in #64. The import uses `OrderImportService` unchanged; a failed or cancelled import may leave earlier orders saved, and a re-run repairs it because the save is an upsert. This feature does not edit the #64 order-package modules, does not wrap the import in its own transaction, and does not emulate atomicity.
- **PD-12 Registry entry shape.** The merged registry is `ORDER_SOURCES` in `desktop/renderer/orders/sources.ts`, validated by `validateOrderSources`, with entry type `OrderSourceEntry` (`id`, `label`, `Panel`). This feature supplies one entry of that type and no more.
- **PD-13 Rounding.** Charge amounts are quantized to cents with `ROUND_HALF_EVEN` after summation; line amounts are never rounded (a line total that is not a whole number of cents is left `None`).
- **PD-15 Amount mapping.** As in `### Amounts against the order-model invariants`: `line_total` is the pre-tax `Quantity * Unit Price`, never `Total Owed`; `Total Owed` feeds only the order total and the charges; an order that would violate an invariant raises `ExportOrderError` and is never altered.
- **PD-14 Result vocabulary.** Flags are lowercase tokens: `unshipped_items`, `amount_reconciliation`, `partial_gift_payment`, `refund_unlinked`. The token `non_usd_currency` is not used under PD-10 fallback (b), because non-USD orders are skipped and counted instead.

## Constraints & Risks

- The repository is public: fixtures are hand-built synthetic CSV and archive content with invented order numbers (for example `111-0000000-0000001`), products, amounts, and dates, built as in-memory bytes in test helpers; never a real export. Order identifiers use only the digits 0 and 1 and tracking tokens start with letters so the privacy scanner (`PRV003`, `PRV004`) stays green.
- The export layout is controlled by Amazon and can change; the adapter validates the header set and fails fast on drift. Every column assumption in this spec is unverified against first-party documentation.
- Charge amounts are an inference from per-line `Total Owed` values; flags mark the cases where the inference may not equal the card charge.
- Depends on child 1 (storage and settings) and child 3 (order model, adapter interface, import service, Orders view registry); both are merged into the integration branch.
- An export whose values violate an order invariant (for example refunds that include shipping and exceed `line_total + item_tax`) fails the read with `ExportOrderError`; whether such exports occur is unverified.
- Non-functional: Windows is the target platform; every amount is exact `Decimal`; no error message, log line, or sidecar payload contains a cell value, address, or payment label; tests use no temporary files, real waits, or network.
- Coverage thresholds of `CLAUDE.md` (85% line, 75% branch) apply per new or modified production file in Python and TypeScript. The thin filesystem module and the dispatcher edit are the likely shortfalls and are covered by tests that monkeypatch the filesystem callables at their import location.

## Implementation Strategy

- Python modules under `quicken_helper/orders/adapters/amazon/`: `errors.py` (error types), `source.py` (`ExportSource` Protocol, ZIP and directory sources, injected listing and read callables), `columns.py` (required set, aliases, `classify_csv`), `parsing.py` (pure `parse_amount`, `parse_timestamp`, `parse_quantity`, `read_rows`), `mapper.py` (rows to `Order` and `OrderItem`, amount mapping, non-USD and cancelled handling, flags), `charges.py` (shipment grouping), `returns.py` (return and refund linking), `adapter.py` (`AmazonExportAdapter` and the orchestrating function; the only module that takes the progress reporter, cancellation token, and import service). Pure logic stays separate from I/O.
- Sidecar: `handlers_orders_amazon.py` with `AMAZON_ORDER_HANDLERS`, merged in `dispatcher.py`; one `SidecarServices` field; the dispatcher docstring updated.
- Desktop: panel files under `desktop/renderer/orders/amazon/`, one registry entry, `v1-methods.ts` additions, and (PD-9) at most one literal added to the `TaskMethod` union. The new files follow the renderer layer rules (no Node or Electron import, no window reference).
- Dependencies: none added. `hypothesis` is used for the `Decimal` parse property test only if already a development dependency.
- Rollout: none; the panel appears when the entry is registered.
- Shared files (`dispatcher.py`, `context.py`, `v1-methods.ts`, `useSidecarTask.ts`) gain only small additions; new logic lives in new modules, and logical line counts are measured before editing against the file-size policy.

## Acceptance Criteria

- [x] `AmazonExportAdapter` implements `OrderSourceAdapter` and reads an export from a ZIP archive, from one nested ZIP level within the PD-2 bounds, and from an extracted folder through the `ExportSource` seam, each verified with in-memory fixtures and no temporary file.
- [x] Each CSV is classified by header signature; a header lacking a required column or carrying an unrecognized required-looking column raises `ExportHeaderError` that names the file and lists all differences in one message, and extra unknown columns alone do not fail the import and appear in `unrecognized_columns`.
- [x] Every column in the mapping table parses into the E6 model with exact `Decimal` amounts (thousands comma, quote-wrapped negative discount, and sentinel values tested), and a property test shows the amount parse round-trips for generated plain and comma-grouped values with no `float` on any path; the amounts map to the model fields as in `### Amounts against the order-model invariants` (`line_total` is `Quantity * Unit Price`, never `Total Owed`; an unreconciled order has `total` `None` and the flag `amount_reconciliation`), and an order whose values would violate an invariant raises `ExportOrderError` naming file, row, and check, with no amount altered.
- [x] A non-USD `Currency` skips the order and counts it as `skipped_non_usd_count` (PD-10 fallback (b)), with no conversion and no currency or flag stored.
- [x] Rows sharing a shipment key within one order produce one `OrderCharge` whose amount is their cent-quantized line-total sum and whose charge date is the earliest ship date; an order with two shipments yields two charges, and unshipped rows yield `unshipped_items` and no charge.
- [x] A return-request row marks the matching item returned (including the duplicate-ASIN rule) and a refund row links to the returned item as an `OrderRefund`, or, when no unique link exists, stores no refund and reports the order with `refund_unlinked`; a return or refund row for an unknown, wholly cancelled, or non-USD order increments `orphan_refund_count` and raises no error.
- [x] An order dated before the sync start date setting is skipped by the import service, an order on the start date is imported, and an order the day after is imported, with the date supplied as a parameter in tests; cancelled rows are excluded and counted.
- [x] Importing the same export twice through the child 3 import service against in-memory SQLite leaves the same order, item, and charge rows and creates no duplicate.
- [x] A malformed header, unparsable value, corrupt archive, missing order-history file, or archive over the bounds raises the matching typed error from `adapter.read`, and the error surfaces unchanged through the orchestrating function; a test plants a sentinel cell value and shows it appears in no error message and no log record; a failure or cancellation during the per-order writes surfaces unchanged with earlier orders left saved (no adapter transaction), and a re-run of the same export leaves the store equal to one complete import (PD-11).
- [x] The sidecar method `orders.amazon.import` returns a `task_id`, reports progress per classified file, finishes with the counts result, honors cancellation with -32006, rejects invalid params with -32602 before a task starts, maps `AmazonExportError` to -32004 with `data` and `OSError` to -32003, verified by handler tests with a fake `import_amazon_export`.
- [x] The method has a schema, request, response, and finished examples under `contracts/sidecar-protocol/v1/`; the handshake example and `D3_METHODS` list it; Python contract tests validate every example and dispatcher message; `protocol_version` stays `1.0`; and no existing method, schema, or example changes other than the handshake method list.
- [x] The TypeScript contract tests validate the same method with Ajv through `MethodMap` and `methodNameRecord`, and the method is renderer-callable through the existing derived allowlist.
- [ ] The Amazon import panel is in its own files under `desktop/renderer/orders/amazon/`, is registered by exactly one entry in `desktop/renderer/orders/sources.ts`, selects a ZIP through the existing `openFile` bridge, and tests with a fake bridge show progress, cancel, the result summary, and the precise error display.
- [ ] Every new or modified production file in Python and TypeScript meets 85% line and 75% branch coverage in the per-file coverage report, with all fixtures held as in-memory bytes or strings, no temporary files, no real waits, and no network.
- [ ] The Python toolchain (Black, Ruff, Pyright strict) and the TypeScript toolchain (format, lint, typecheck, `lint:arch`, Jest, renderer build) pass, and the `Privacy scan` over the branch is green with only synthetic content. (pending integration CI)

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests or demos
- [ ] Behavior matches acceptance criteria in all documented environments
- [ ] Tests updated/added (unit/integration as applicable)
- [ ] Edge cases and error handling covered by tests
- [ ] Docs updated (README, .dev/active/... links)
- [ ] Telemetry/logging added or updated (if applicable)
- [ ] Toolchain pass completed (format → lint → type-check → test)

## Seeded Test Conditions (from potential)

- [ ] Unit coverage of column mapping, Decimal parsing, date filtering, return linking, and header validation
- [ ] Idempotent re-import against in-memory SQLite through the child 3 import service
- [ ] Sidecar contract tests in Python and TypeScript for the new method
