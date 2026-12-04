# amazon-export-adapter — Spec

- **Issue:** #65
- **Parent (optional):** epic all-in-one-helper (#62), child 4, wave 2, complexity C2
- **Owner:** repository owner
- **Last Updated:** 2026-12-03
- **Status:** Draft
- **Version:** 1.0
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

Exact class names, method signatures, the settings accessor name, and the registry entry type are not known until those children merge. The first plan task is a contract check against the merged code; where this spec names an upstream member, the name is provisional and the merged name governs. Any mismatch that cannot be absorbed inside this child's own files is a dependency on the child that owns it and is reported, not worked around by editing that child's files silently (see Planner decisions PD-10 to PD-12).

## Scope

- New package `quicken_helper/orders/adapters/amazon/` (modules in `## Implementation Strategy`).
- New sidecar handler module `quicken_helper/sidecar/handlers_orders_amazon.py`, one `SidecarServices` field, one merge in `dispatcher.py`, and the contract files for one new method.
- New renderer files under `desktop/renderer/orders/amazon/`, one entry in `desktop/renderer/orders/sources.ts`, and the protocol type additions in `desktop/shared/protocol/v1-methods.ts`.
- Tests mirrored under `tests/orders/adapters/amazon/`, `tests/sidecar/`, `tests/desktop/contracts/`, `tests/desktop/shared/protocol/`, and `tests/desktop/renderer/orders/amazon/`.

## Non-Goals

- No session-based Amazon sync, no Amazon login, no network call, and no automated download of the export (E7). The user requests and downloads the export from Amazon manually.
- No parsing of digital-content orders or cart history; they are classified and listed as ignored (PD-7).
- No currency conversion; non-USD amounts are kept as exported and flagged.
- No folder-selection option in the file dialog bridge (PD-3).
- No change to the order model, import service, matcher, or storage owned by children 1 and 3, except the contingencies named in PD-10 to PD-12.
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
| `Currency` | `Order` currency and the `non_usd_currency` flag | A value other than `USD` flags the order; the code is retained; amounts are never converted (PD-10). |
| `Product Name` | `OrderItem` description | Kept as exported; the sentinel `Not Available` is a value error. |
| `ASIN` | `OrderItem` product reference; return-linking key | Not exposed over the sidecar. |
| `Quantity` (alias `Original Quantity`) | `OrderItem` quantity | Positive integer; otherwise a value error. |
| `Unit Price` | `OrderItem` unit price | `Decimal`; plain decimal, thousands comma accepted inside quotes. |
| `Unit Price Tax` | `OrderItem` item tax | `Decimal`; the item tax is `Unit Price Tax` as listed. |
| `Total Owed` (alias `Total Amount`) | `OrderItem` line total | `Decimal`; includes tax, shipping, and discounts (research A4). |
| `Shipping Charge` | `Order` shipping (sum over rows) and reconciliation input | `Decimal`; missing numeric treated as `0`. |
| `Total Discounts` | reconciliation input | `Decimal`; may be negative and quote-wrapped. |
| `Order Status` | row filter | A value containing `cancel` (case-insensitive) excludes the row; the count is reported as `cancelled_row_count`. An order with no remaining row is not imported. |
| `Ship Date` | `OrderCharge` charge date; shipment key | UTC timestamp or the sentinel `Not Available`. |
| `Carrier Name & Tracking Number` | shipment key | Tracking token when not a sentinel. |
| `Payment Instrument Type` | `partial_gift_payment` flag only | Read as an opaque label; the value is never stored with digits, logged, or returned. |
| `Shipping Address`, `Billing Address`, gift columns, `Item Serial Number`, `Purchase Order Number`, other columns | not read | Optional; ignored; never stored, logged, or sent over the sidecar. |

Order totals follow E6: order subtotal is the sum of `Unit Price * Quantity`, tax is the sum of `Unit Price Tax * Quantity`, shipping is the sum of `Shipping Charge`, and the total is the sum of the line totals. Because the sources do not state whether tax, shipping, and discount are per unit or per line, a row where `Quantity * (Unit Price + Unit Price Tax) + Shipping Charge + Total Discounts` differs from the line total keeps the line total unchanged and adds the order flag `amount_reconciliation`; the import does not fail.

### Per-shipment charges (E6 `OrderCharge`)

1. A shipment key per row is the tracking token of `Carrier Name & Tracking Number` when it is not a sentinel, otherwise the UTC date of `Ship Date` when it is not a sentinel; a row with neither has no shipment.
2. Within one order, the line totals of rows sharing a shipment key are summed. Each sum is one `OrderCharge` with `Decimal` amount quantized to cents and a charge date equal to the earliest `Ship Date` date of the group. One order can therefore have several charges.
3. Rows with no shipment add items but no charge, and the order carries the flag `unshipped_items`.
4. A `Payment Instrument Type` that names a gift or promotional balance adds the flag `partial_gift_payment`, because the card charge can be lower than the derived amount.
5. Charge and item collections are rebuilt deterministically (stable sort by ship date, then row order), so identical input yields identical stored state.

The charge amounts are derived, not exported; the flags above tell the matcher and the review screen that the derivation is an inference.

### Returns and refunds

- Return and refund files are optional. A CSV is a refund file when it has `Order ID` and a refund-amount column (`Refund Amount` or `Amount Refunded`). It is a return-request file when it has `Order ID`, a return-reason column (`Return Reason Code`, `Return Reason`, or `Reason`), and `ASIN` or a product column. An unclassifiable CSV is ignored and listed.
- A return-request row marks the matching `OrderItem` as returned, matched by `Order ID` plus `ASIN`; when several lines share one ASIN in one order, the first unmarked line in row order is marked per returned quantity.
- A refund row links to the returned item by `Order ID` plus `ASIN` when the file carries an ASIN; otherwise to the order's returned item when exactly one item is marked returned; otherwise it attaches to the order only with the flag `refund_unlinked`.
- A return or refund row whose order is absent (skipped by date or unknown) is counted as `orphan_refund_count` and is not an error.

### Date filter

An order whose UTC order date is before the sync start date setting is skipped and counted as `skipped_before_start_count`. The comparison is inclusive: an order on the start date is imported. The default start date is 2025-01-01 (E3, E6). The adapter receives the start date as a parameter; the sidecar handler reads it from the settings accessor of child 1.

### Failure behavior and ordering

Processing order: open the source, classify every CSV, validate the headers of every classified file, parse all rows, filter by start date, map, derive charges, link returns and refunds, then make one call to the child 3 import service. All parsing completes before any write, so a failure leaves the store in its pre-import state.

Fail-fast conditions, each raising a typed error derived from `AmazonExportError`:

- `ExportLayoutError`: unreadable or corrupt archive, no order-history CSV found, nested ZIP beyond one level or beyond the bounds.
- `ExportHeaderError`: a classified file lacks a required column. The message names the file, lists every missing required column and every header present that is neither required, known-optional, nor an alias, in one message. Unknown extra columns alone are not an error when every required column is present; they are reported as `unrecognized_columns`.
- `ExportValueError`: an unparsable date, amount, or quantity. The error carries file name, column name, and row number; it never carries the cell value.

### Progress and cancellation

Progress starts with `start(total=<number of classified CSV entries>, label="Reading Amazon export")` and advances by one per file. Cancellation is checked between files, every fixed number of rows during parsing, and once immediately before the import call. The import call itself is not interrupted, so the write stays atomic when the child 3 service is atomic (PD-11).

### Idempotence

Importing the same export twice creates no duplicate orders, items, or charges: the child 3 service upserts by (`amazon`, order identifier) and replaces the order content with the deterministic rebuild above.

## Inputs / Outputs

- Input: a ZIP file path or a folder path (sidecar `path` param); the sync start date from the settings accessor.
- Output of the Python entry point: an import result with counts `orders_imported`, `items_imported`, `charges_imported`, `skipped_before_start_count`, `cancelled_row_count`, `orphan_refund_count`, `non_usd_order_count`, and `flagged_order_count`, plus `ignored_files` and `unrecognized_columns` (lists of names). Names only; no cell values.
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
| `AmazonExportError` | -32004 `input_parse_error` | `data` holds `detail` and, where they apply, `file`, `missing_columns`, `unexpected_columns`, `row`. No cell value. |
| `OSError` reading the source | -32003 `io_error` | Existing mapping. |
| Cancellation | -32006 `task_cancelled` | Existing mapping. |
| Any other exception | -32603 | Existing mapping; only the exception type name is returned. |

- Contract files: `contracts/sidecar-protocol/v1/methods/orders.amazon.import.schema.json` (with `params`, `result`, `request`, `response`, `finished_result`, and `finished` definitions), examples `orders.amazon.import.request.json`, `.response.json`, and `.finished.json`, and the new name added to `examples/system.handshake.response.json`.
- Python seam: `SidecarServices.import_amazon_export` (production default calls the adapter service), so handler tests use a fake and no file.
- TypeScript: `MethodMap` and `methodNameRecord` entries in `desktop/shared/protocol/v1-methods.ts`; the Ajv contract fixture; the method becomes renderer-callable through the existing allowlist derivation without another allowlist edit.

Renderer: the Amazon import panel lives in `desktop/renderer/orders/amazon/` (component, state reducer, API adapter) and is registered by one entry in `desktop/renderer/orders/sources.ts`. The panel calls `openFile` with the filter `{ name: "Amazon export", extensions: ["zip"] }`, starts `orders.amazon.import`, shows progress, offers cancel, and shows the result counts, flags, ignored files, or the precise error.

## Data & State

- The adapter is stateless. All persistence goes through the child 3 import service; this feature adds no table, no migration, and no repository.
- Invariants: amounts are `Decimal` and never `float`; order identifiers are unchanged from the export; the stored order carries no address and no payment digits; a failed import writes nothing.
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
- **PD-9 Shared TypeScript union.** `TaskMethod` in `desktop/renderer/merge/useSidecarTask.ts` is a closed union. If child 3 has not generalized it, this feature extends it by one literal, or builds the panel's API adapter on the generic call path if child 3 provides one. The plan checks the merged state first.
- **PD-10 Currency and review flags in the child 3 model.** Assumed: `Order` has a `currency` field and a `review_flags` collection. If either is missing at execution time, the dependency is named to child 3 and the order of preference is: (a) child 3 adds the field on its integration branch before this feature merges; (b) if that is not possible, this feature skips non-USD orders, counts them as `skipped_non_usd_count`, and reports all flags only in the import result, never in the store. Fallback (b) keeps this child within its own files and is recorded in the plan as a known gap.
- **PD-11 Atomic import call.** The child 3 import service is required to write one call in one transaction. If it is not atomic when this feature executes, a plan task makes it a single transaction in child 3's repository before this feature merges; the adapter does not wrap or emulate it.
- **PD-12 Registry entry shape.** The shape of an entry in `desktop/renderer/orders/sources.ts` is child 3's. This feature supplies one entry of the merged type and no more. If the registry is absent when this feature executes, execution is blocked on child 3 and the dependency is reported.
- **PD-13 Rounding.** Charge amounts are quantized to cents with `ROUND_HALF_EVEN` after summation; line amounts are never rounded.
- **PD-14 Result vocabulary.** Flags are lowercase tokens: `non_usd_currency`, `unshipped_items`, `amount_reconciliation`, `partial_gift_payment`, `refund_unlinked`.

## Constraints & Risks

- The repository is public: fixtures are hand-built synthetic CSV and archive content with invented order numbers (for example `111-0000000-0000001`), products, amounts, and dates, built as in-memory bytes in test helpers; never a real export. Order identifiers use only the digits 0 and 1 and tracking tokens start with letters so the privacy scanner (`PRV003`, `PRV004`) stays green.
- The export layout is controlled by Amazon and can change; the adapter validates the header set and fails fast on drift. Every column assumption in this spec is unverified against first-party documentation.
- Charge amounts are an inference from per-line totals; flags mark the cases where the inference may not equal the card charge.
- Depends on child 1 (storage and settings) and child 3 (order model, adapter interface, import service, Orders view registry); both are unmerged when this spec is written.
- Non-functional: Windows is the target platform; every amount is exact `Decimal`; no error message, log line, or sidecar payload contains a cell value, address, or payment label; tests use no temporary files, real waits, or network.
- Coverage thresholds of `CLAUDE.md` (85% line, 75% branch) apply per new or modified production file in Python and TypeScript. The thin filesystem module and the dispatcher edit are the likely shortfalls and are covered by tests that monkeypatch the filesystem callables at their import location.

## Implementation Strategy

- Python modules under `quicken_helper/orders/adapters/amazon/`: `errors.py` (error types), `source.py` (`ExportSource` Protocol, ZIP and directory sources, injected listing and read callables), `columns.py` (required set, aliases, `classify_csv`), `parsing.py` (pure `parse_amount`, `parse_timestamp`, `parse_quantity`, `read_rows`), `mapper.py` (rows to `Order` and `OrderItem`, filter, cancelled handling, flags), `charges.py` (shipment grouping), `returns.py` (return and refund linking), `adapter.py` (`AmazonExportAdapter` and the orchestrating function; the only module that takes the progress reporter, cancellation token, and import service). Pure logic stays separate from I/O.
- Sidecar: `handlers_orders_amazon.py` with `AMAZON_ORDER_HANDLERS`, merged in `dispatcher.py`; one `SidecarServices` field; the dispatcher docstring updated.
- Desktop: panel files under `desktop/renderer/orders/amazon/`, one registry entry, `v1-methods.ts` additions, and (PD-9) at most one literal added to the `TaskMethod` union. The new files follow the renderer layer rules (no Node or Electron import, no window reference).
- Dependencies: none added. `hypothesis` is used for the `Decimal` parse property test only if already a development dependency.
- Rollout: none; the panel appears when the entry is registered.
- Shared files (`dispatcher.py`, `context.py`, `v1-methods.ts`, `useSidecarTask.ts`) gain only small additions; new logic lives in new modules, and logical line counts are measured before editing against the file-size policy.

## Acceptance Criteria

- [ ] `AmazonExportAdapter` implements `OrderSourceAdapter` and reads an export from a ZIP archive, from one nested ZIP level within the PD-2 bounds, and from an extracted folder through the `ExportSource` seam, each verified with in-memory fixtures and no temporary file.
- [ ] Each CSV is classified by header signature; a header lacking a required column or carrying an unrecognized required-looking column raises `ExportHeaderError` that names the file and lists all differences in one message, and extra unknown columns alone do not fail the import and appear in `unrecognized_columns`.
- [ ] Every column in the mapping table parses into the E6 model with exact `Decimal` amounts (thousands comma, quote-wrapped negative discount, and sentinel values tested), and a property test shows the amount parse round-trips for generated plain and comma-grouped values with no `float` on any path.
- [ ] A non-USD `Currency` flags the order as `non_usd_currency` with the code retained and no conversion, or, under the PD-10 fallback, skips the order and counts it as `skipped_non_usd_count`; the chosen branch is recorded in the plan and tested.
- [ ] Rows sharing a shipment key within one order produce one `OrderCharge` whose amount is their cent-quantized line-total sum and whose charge date is the earliest ship date; an order with two shipments yields two charges, and unshipped rows yield `unshipped_items` and no charge.
- [ ] A return-request row marks the matching item returned (including the duplicate-ASIN rule) and a refund row links to the returned item or, when no unique link exists, to the order with `refund_unlinked`; a return or refund row for a skipped or unknown order increments `orphan_refund_count` and raises no error.
- [ ] An order dated before the sync start date setting is skipped, an order on the start date is imported, and an order the day after is imported, with the date supplied as a parameter in tests; cancelled rows are excluded and counted.
- [ ] Importing the same export twice through the child 3 import service against in-memory SQLite leaves the same order, item, and charge rows and creates no duplicate.
- [ ] A malformed header, unparsable value, corrupt archive, missing order-history file, or archive over the bounds raises the matching typed error before any write, a test with a failing late row proves the store is unchanged, and a test plants a sentinel cell value and shows it appears in no error message and no log record.
- [ ] The sidecar method `orders.amazon.import` returns a `task_id`, reports progress per classified file, finishes with the counts result, honors cancellation with -32006, rejects invalid params with -32602 before a task starts, maps `AmazonExportError` to -32004 with `data` and `OSError` to -32003, verified by handler tests with a fake `import_amazon_export`.
- [ ] The method has a schema, request, response, and finished examples under `contracts/sidecar-protocol/v1/`; the handshake example and `D3_METHODS` list it; Python contract tests validate every example and dispatcher message; `protocol_version` stays `1.0`; and no existing method, schema, or example changes other than the handshake method list.
- [ ] The TypeScript contract tests validate the same method with Ajv through `MethodMap` and `methodNameRecord`, and the method is renderer-callable through the existing derived allowlist.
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
