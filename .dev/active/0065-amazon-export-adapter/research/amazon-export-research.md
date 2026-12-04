# Research: Amazon export adapter (Issue #65, epic #62 child 4)

- Mode: preparation. Scope: decisions E2, E3, E6, E7, E12, E14 of `.dev/epics/all-in-one-helper/epic.md`.
- Filename stamp note: this file uses the orchestrator-supplied name; the researcher has no clock tool.
- Privacy: every example row below is invented. No value was copied from any real export or forum post.

## Source Quality Statement

Amazon's own help and privacy pages returned HTTP 503 to `WebFetch` (two different URLs, three attempts), and
general web search engines returned a bot check or irrelevant results. No first-party documentation of the export
was read. The Amazon facts below therefore rest on:

- S1: README and source of `moinsen-dev/orderlens` on GitHub (a public parser of the Amazon export): `README.md`,
  `src/lib/amazon/{detect,ingest,orderHistory,misc,digital}.ts`, `src/lib/csv.ts`, `src/lib/__tests__/parsing.test.ts`.
  The test file is a hand-built fixture by that project, not an Amazon document.
- S2: `SciTee/orderlens` on GitHub (a Python parser): `docs/getting-your-amazon-data.md`,
  `src/orderlens/parser/gdpr_export.py`, `src/orderlens/parser/_common.py`, `tests/fixtures/gdpr_order_history.csv`
  (also a project-built fixture).
- S3: the owner-written column list in the issue text (`.dev/active/0065-amazon-export-adapter/issue.md` and the
  research request): Website, Order ID, Order Date, Purchase Order Number, Currency, Unit Price, Unit Price Tax,
  Shipping Charge, Total Discounts, Total Owed, Shipment Item Subtotal, Shipment Item Subtotal Tax, ASIN, Product
  Condition, Quantity, Payment Instrument Type, Order Status, Shipment Status, Ship Date, Shipping Option, Shipping
  Address, Billing Address, Carrier Name & Tracking Number, Product Name, gift fields, Item Serial Number.

Consequence: no column below is "verified against Amazon documentation". The design therefore must not trust the
exact header set (see `## Recommendations`, strict header validation with named differences).

## Part A: Amazon "Request Your Data" Export

Confidence legend: H = stated by two independent sources; M = one source or owner statement; L = recollection or
inference, unverified.

### A1. Archive layout

| Fact | Confidence | Source |
|---|---|---|
| The export is requested under Account, Privacy, "Request my data"; the user picks "Your Orders" or all data; Amazon emails a download link after hours to days. | M | S2 `docs/getting-your-amazon-data.md` |
| The "Your Orders" archive is a ZIP (S1 names it `Your Orders.zip`) that holds many files; a parser finds the order-history CSV among them and ignores the rest. | M | S1 README, S2 doc |
| Order-history member names recognized by a parser: `Retail.OrderHistory.*.csv`, `Order History.csv`; other members: `Digital Content Orders.csv`, `Refund Details.csv`, `Return Requests.csv`, `Cart History.csv`. | M (S1 only) | S1 README |
| File names are localized, so S1 classifies each CSV by its column layout, not its name; S2 likewise inspects each CSV's content and matches no file-name pattern. | H | S1 `detect.ts`, S2 `gdpr_export.py` |
| Both parsers treat the archive as a flat list of `.csv` entries at any folder depth and do not recurse into a ZIP inside the ZIP; S1 skips `__MACOSX` entries and flattens to the base name. | M | S1 `ingest.ts`, S2 `gdpr_export.py` |
| Folder names of the form `Retail.OrderHistory.1/Retail.OrderHistory.1.csv`, numbered `.2`, `.3` when split; `Retail.CustomerReturns.*`, `Retail.OrdersReturned.*` folders for returns and refunds. | L | owner request text; no fetched source confirms them |
| Whether the outer archive may contain an inner ZIP (for example the per-category ZIP inside a full export). | Unverified | neither parser handles it |

Conservative design: treat the export as a set of CSV entries found at any depth, whether the user selects a ZIP or
an extracted folder; support at most one level of nested ZIP (an inner `.zip` entry is opened from memory) with
bounds on entry count and total uncompressed size to guard against archive bombs; classify each CSV by header
signature, with a file-name prefix (`Retail.OrderHistory`) only as a tiebreaker; ignore everything else and list the
ignored names in the import result.

### A2. Order-history CSV columns

Two header generations appear in the sources, so the header set varies:

- S3 (owner list, US-style): `Website`, `Order ID`, `Order Date`, `Purchase Order Number`, `Currency`, `Unit Price`,
  `Unit Price Tax`, `Shipping Charge`, `Total Discounts`, `Total Owed`, `Shipment Item Subtotal`,
  `Shipment Item Subtotal Tax`, `ASIN`, `Product Condition`, `Quantity`, `Payment Instrument Type`, `Order Status`,
  `Shipment Status`, `Ship Date`, `Shipping Option`, `Shipping Address`, `Billing Address`,
  `Carrier Name & Tracking Number`, `Product Name`, gift columns, `Item Serial Number`.
- S1 fixture (a different region and generation): `ASIN`, `Billing Address`, `Carrier Name & Tracking Number`,
  `Currency`, `Gift Message`, `Order Date`, `Order ID`, `Order Status`, `Original Quantity`, `Payment Method Type`,
  `Product Condition`, `Product Name`, `Ship Date`, `Shipment Item Subtotal`, `Shipping Charge`, `Shipping Option`,
  `Total Amount`, `Total Discounts`, `Unit Price`, `Unit Price Tax`, `Website`. It names the line total
  `Total Amount`, not `Total Owed`, and the quantity `Original Quantity`, not `Quantity`.
- S1 parser aliases (first match wins): quantity `Original Quantity | Quantity | Quantity Ordered | Item Quantity`;
  line total `Total Amount | Total Owed | Item Total | Item Net Total`; payment `Payment Method Type | Payment
  Instrument Type | Payment Method`; ASIN `ASIN | ASIN/ISBN | ASIN/ISBN Number`.
- S2 fixture is the shorter "order report" shape: `Order Date,Order ID,Product Name,Quantity,Unit Price,Total Owed,ASIN/ISBN`.

Recommended required set for this adapter (the columns the E6 mapping consumes): `Order ID`, `Order Date`,
`Product Name`, `ASIN`, `Currency`, `Unit Price`, `Unit Price Tax`, `Shipping Charge`, `Total Discounts`,
`Total Owed`, `Quantity`, `Order Status`, `Ship Date`, `Carrier Name & Tracking Number`, `Payment Instrument Type`,
`Website`. Aliases accepted for exactly two columns that the sources show vary: `Original Quantity` for `Quantity` and
`Total Amount` for `Total Owed`. Every other column is optional and ignored. `Shipping Address` and `Billing Address`
are never read into the model (see A5 and Recommendations).

Value formats (confidence M, from the S1 fixture and `csv.ts` comments; none confirmed against Amazon):

| Aspect | Observation |
|---|---|
| Row grain | One CSV row per ordered line item (S1: "each CSV row becomes one OrderItem"). A shipment is expressed by per-row `Ship Date` and `Carrier Name & Tracking Number`, not by a separate row type. |
| Date and time | ISO 8601 UTC timestamp ending in `Z` (for example `2025-03-05T14:22:10Z`). S1 also accepts `M/D/YYYY` and `D.M.YYYY` for other exports; S2's report-style fixture uses `YYYY-MM-DD`. |
| Amounts | Plain decimals with a dot and no currency symbol; values of 1,000 or more can carry a quoted comma thousands separator (`"1,016.38"`); a missing numeric can be `0`. A discount can be negative and wrapped as a quoted string (`'-18'` shape). S2's report-style fixture uses a comma decimal separator; S1 documents locale variants by region. |
| Sentinels | `Not Available` (in carrier, payment, condition, name, ship date) and `Not Applicable` (shipping option) appear in cancelled rows. |
| Encoding | UTF-8 with a byte-order mark in the S1 fixture; S1 strips a leading BOM from the text and from each header; older rows may be double-encoded (UTF-8 read as Latin-1, "mojibake"); S1 comments say headers are occasionally quote-wrapped. |
| Currency | An explicit `Currency` column exists; S1 infers from `Website` only when it is absent. |
| Order ID shape | `NNN-NNNNNNN-NNNNNNN` (digit groups of 3, 7, 7) in the S1 fixture. |
| Payment instrument | `<Brand> - <last four digits>` (S1 fixture shape): the value carries card digits and must not be persisted or logged. |

Synthetic example, fully invented (header abbreviated; all values fictional):

```text
Website,Order ID,Order Date,Currency,Unit Price,Unit Price Tax,Shipping Charge,Total Discounts,Total Owed,ASIN,Quantity,Order Status,Ship Date,Product Name
Amazon.com,111-0000000-0000001,2025-03-05T14:22:10Z,USD,10.00,0.80,0,0,10.80,B000SYNTH1,1,Closed,2025-03-06T08:00:00Z,Synthetic Widget
Amazon.com,111-0000000-0000001,2025-03-05T14:22:10Z,USD,5.00,0.40,0,0,10.80,B000SYNTH2,2,Closed,2025-03-07T08:00:00Z,Synthetic Gadget
Amazon.com,111-0000000-0000002,2025-03-09T09:00:00Z,USD,0,0,0,0,0,B000SYNTH3,1,Cancelled,Not Available,Synthetic Cable
```

### A3. Return and refund files

| Fact | Confidence | Source |
|---|---|---|
| A refund file is recognized by columns `Order ID` plus `Refund Amount`; S1 reads amount `Refund Amount | Amount Refunded`, date `Refund Date | Creation Date | Request Date`, currency `Currency | Currency Code`, quantity `Quantity`, reason `Reversal Reason | Return Reason | Reason`, status `Refund Status | Reversal Status | Payment Status`, site `Website | Marketplace`. | M | S1 `misc.ts`, `detect.ts` |
| A return-request file is recognized by the column `Return Reason Code`; S1 reads `Order ID`, `ASIN | ASIN/ISBN`, `Product Name | Title`, `Return Reason Code | Return Reason`, `Return Shipping Method`. | M | S1 `misc.ts`, `detect.ts` |
| Links to order rows: `Order ID` (both file types) and `ASIN` (return requests only); a refund file carries no ASIN in the S1 column list, so a refund links to an order and, only when a quantity or amount identifies it, to an item. | M | S1 `misc.ts` |
| In the S2 report-style fixture a return appears as a negative amount and a "(Return)" marker in the product name. | M | S2 fixture |
| US file names (`Retail.CustomerReturns.1`, `Retail.OrdersReturned.*`) and column sets. | L | not verified |

Conservative handling: refund and return files are optional. A CSV is classified as a refund file only when
`Order ID` and a refund-amount alias are both present, and as a return-request file only when `Order ID` and
`ASIN` or a product column plus a return-reason alias are present. An unclassifiable CSV is ignored and reported. A
classified file with a missing required column or an unparsable value fails the import with the file, column, and
row number named.

### A4. Per-shipment charges and payment amounts

- No column in any source carries the amount of an individual card charge. `Total Owed` (or `Total Amount`) is a
  per-line figure; payments are not itemized (M; S1 comments state the line total already includes tax, shipping, and
  discounts).
- Amazon charges a card at shipment, so one order can produce several card charges, each covering the items of one
  shipment (L: widely reported behavior, not confirmed from a fetched Amazon page).
- Therefore `OrderCharge` amounts must be derived, and the derivation is an inference the matcher must treat as such.

Recommended derivation (fails safe, never guesses):

1. Build a shipment key per row: tracking token of `Carrier Name & Tracking Number` when it is not a sentinel,
   otherwise the UTC calendar date of `Ship Date` when it is not a sentinel; a row with neither has no shipment.
2. Within one order, sum the line totals (`Total Owed` alias) of the rows that share a shipment key. Each sum is one
   `OrderCharge` with `charge_date` = the earliest `Ship Date` date of the group and amount quantized to cents with
   `Decimal`.
3. Rows without a shipment (not yet shipped) add items but no charge; the order carries the flag
   `unshipped_items`.
4. Reconciliation per row: `Quantity * (Unit Price + Unit Price Tax) + Shipping Charge + Total Discounts` compared
   with the line total. The sources do not state whether tax, shipping, and discount are per unit or per line, so a
   mismatch does not fail the import; it adds the flag `amount_reconciliation` to the order and leaves the line
   total unchanged.
5. A `Payment Instrument Type` that names a gift or promotional balance adds the flag `partial_gift_payment`: the
   card charge can be lower than the derived amount.

Limitation to hand to child 3: the E6 match window runs from the order date through 5 days after, but a charge
posts at shipment and a shipment can ship later than 5 days after the order. The adapter supplies `charge_date`;
whether the matcher keys its window on the charge date is a child 3 decision (see Open Questions).

### A5. Cancelled, digital, gift, and non-USD rows

| Case | Appearance (source) | Handling |
|---|---|---|
| Cancelled | `Order Status` `Cancelled`; sentinels and zeros in other fields (S1 fixture; S1 treats any status matching `cancel` as cancelled, case-insensitive). | Rows whose status contains `cancel` (case-insensitive) are excluded and counted as `cancelled_row_count`; an order with no remaining row is not imported. Non-cancelled rows of a partly cancelled order are kept. |
| Digital orders | A different file with columns such as `Digital Order Item ID`, `Price`, `Price Tax`, `Price Currency Code`, `Fulfilled Date` (S1 `digital.ts`). | Out of scope for this feature (issue names retail order history, returns, and refunds). A digital file is classified, not parsed, and listed in `ignored_files`. |
| Gift card purchase or gift balance payment | Not documented in the sources. | `Payment Instrument Type` is read as an opaque label; gift or promotional text adds `partial_gift_payment`. A gift-card product line is imported like any item. |
| Non-USD | Explicit `Currency` column (S1 fixture shows `EUR`, `GBP`; `Website` `Amazon.de`, `Amazon.co.uk`). | The order is imported with the flag `non_usd_currency` and its currency code retained (requires an `Order.currency` field, see B3); amounts are never converted. If child 3's model has no currency field, the order is skipped and counted as `skipped_non_usd`. |
| Addresses | `Shipping Address`, `Billing Address` columns. | Never read into the model, logged, or sent over the sidecar. |
| Card digits | Inside `Payment Instrument Type`. | Stored, if at all, with every digit removed (brand only); never logged. |
| Row values in errors | Any parse failure. | Error messages carry file name, column name, and row number, never the cell value. |

## Part B: Repository Facts

### B1. Sidecar

- `quicken_helper/sidecar/dispatcher.py`: `Dispatcher.__init__` builds `self._handlers` from the four control methods
  plus `**SESSION_HANDLERS` (from `handlers_session.py`) and `**MATCH_HANDLERS` (from `handlers_match.py`). The
  handshake result `methods` is `Dispatcher.method_names`, the sorted handler names, so a method is advertised by
  adding it to the dispatcher table. The module docstring and comments state "16 D3 names"; the new handler
  module is merged the same way and the docstring is updated.
- Handler shape: `Handler = Callable[[HandlerContext, JsonObject], JsonObject | DeferredStart]`
  (`quicken_helper/sidecar/context.py`). A long-running handler reads params through `payloads.py` (`ParamReader`,
  `read_path_param`, `invalid_param`), checks preconditions, and returns `context.tasks.begin(operation)`, where
  `operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject` (`tasks.py`, alias `TaskOperation`).
  `handle_load_excel` in `handlers_session.py` is the closest model: it converts a `ValueError` to `RpcError`
  `INPUT_PARSE_ERROR` (-32004) with `data={"detail": ...}`.
- `TaskManager` (`tasks.py`): one task at a time (a second long-running request, or any non-control method while a
  task runs, is -32007 `busy`); `begin` allocates `task-<n>`; `NotificationProgressReporter` emits `task.progress`
  from `start(total, label=...)` and `advance(count)`; cancellation is cooperative through
  `CancellationToken` and `check_cancelled` (`quicken_helper/utilities/progress.py`, which raises
  `OperationCancelledError`); `finished_params` and `error_for_exception` map outcomes: `RpcError` as raised,
  `OSError` to -32003, anything else to -32603 with only the exception type name.
- Injection seam: `SidecarServices` (frozen dataclass of callables with production defaults, `context.py`). A new
  field `import_amazon_export` follows the pattern, so handler tests use a fake and no temporary file.
- Contract tree `contracts/sidecar-protocol/v1/`: `methods/<method>.schema.json` (with `$defs` `params`, `result`,
  `request`, `response`, and, for long-running methods, `finished_result` and `finished`); `examples/<method>.request.json`,
  `.response.json`, `.finished.json`; `examples/system.handshake.response.json` lists every method (must gain the
  new name); `common.schema.json` holds `task_ref`.
- Python contract tests: `tests/sidecar/test_sidecar_contract.py` (every example validates, completeness per method
  using `D3_METHODS` and the `LONG_RUNNING` tuple, every dispatcher message validates), `tests/sidecar/sidecar_harness.py`
  (`D3_METHODS` sorted list), `tests/sidecar/test_sidecar_dispatcher.py` (`test_handshake_lists_sorted_d3_methods`
  compares against `D3_METHODS`), plus per-handler tests such as `tests/sidecar/test_sidecar_handlers_session.py`.
- TypeScript contract tests: `desktop/shared/protocol/v1-methods.ts` (`MethodMap`, the `methodNameRecord`
  compile-time-exhaustive record, `METHOD_NAMES`); `tests/desktop/contracts/protocol-v1.contract.test.ts` (typed
  fixture per method validated with Ajv, "method map keys equal the method schema files"); `tests/desktop/shared/protocol/v1-methods.test.ts`;
  `tests/desktop/shared/ipc/channels.test.ts`. `desktop/shared/ipc/channels.ts` derives
  `RENDERER_METHOD_ALLOWLIST` from `METHOD_NAMES` minus `system.` methods, so a new method is renderer-callable
  without another allowlist edit.
- No test asserts a literal method count except through `D3_METHODS` and the relative check
  `METHOD_NAMES.length - 3`; these stay valid when children 3 and 4 both add methods in either merge order.

### B2. Desktop

- Bridge (`desktop/shared/ipc/bridge-api.ts`): `QuickenHelperApi` has six members: `invoke`, `onNotification`,
  `onStatus`, `getStatus`, `openFile(options: OpenFileOptions): Promise<string[] | null>`, `saveFile`.
  `OpenFileOptions` = `{ title?, defaultPath?, filters?: FileFilter[], multiple? }`; `FileFilter` = `{ name, extensions }`.
  A ZIP filter is expressible (`{ name: "Amazon export", extensions: ["zip"] }`).
- Folder selection is not supported: `desktop/main/dialog-adapter.ts` (`createFileDialogs`) passes
  `properties: ["openFile"]` or `["openFile", "multiSelections"]`, and `OpenDialogRequest.properties` in
  `desktop/main/ports.ts` is typed `("openFile" | "multiSelections")[]`. Folder choice needs an additive change across
  `shared/ipc/bridge-api.ts`, `main/ports.ts`, `main/dialog-adapter.ts`, the preload validator, and their tests.
- Calling the sidecar: views use `MergeApi` / `callMethod` / `useMergeApi` (`desktop/renderer/merge/mergeApi.ts`),
  `useSidecarTask` and `createActionRunner` (`desktop/renderer/merge/useSidecarTask.ts`). `TaskMethod` there is a
  closed string-literal union of five methods, and `useSidecarTask` reads the `MergeApiProvider` context, so an Amazon
  panel must render below that provider and its task method must be added to a union (edit the Merge file, or a
  child 3 generalization). `desktop/renderer/convert/` uses a separate adapter (`convertApiAdapter.ts`).
- Layer rules (`CLAUDE.md`, `.dependency-cruiser.cjs`): the renderer imports renderer and shared only; no Node module.
  `tests/desktop/renderer/merge/mergeSourceScan.test.ts` scans Merge sources for window references, `indexOf`
  calls, and Electron or Node imports; the same discipline applies to new files.
- Tests mirror sources under `tests/desktop/` (for example `tests/desktop/renderer/merge/`, `tests/desktop/preload/create-bridge.test.ts`,
  `tests/desktop/main/dialog-adapter.test.ts`). New panel tests belong in `tests/desktop/renderer/orders/amazon/`.
- `desktop/renderer/orders/` does not exist in this worktree. It is created by child 3 (order-model-matcher,
  prepared concurrently, not merged), which owns `desktop/renderer/orders/sources.ts` (E14). Child 4 depends on
  child 3's registry entry shape; that shape is unknown until child 3 merges (dependency D-3).

### B3. Upstream contract (children 1 and 3, not merged)

Checked by glob: `quicken_helper/orders/`, `quicken_helper/storage/`, `quicken_helper/settings/`,
`quicken_helper/credentials/` do not exist. The adapter must consume, per the epic text only:

- E6: `OrderSourceAdapter` (interface for retailer adapters and the receipt input); `Order` (retailer, order
  identifier, order date, items, shipments or charges, subtotal, tax, shipping, fees, total); `OrderItem`
  (description, quantity, unit price, line total, item tax when known, returned flag); `OrderCharge` (amount, charge
  date when known); refunds "linked to the returned item"; idempotent upserts keyed by retailer and order identifier;
  sync from 2025-01-01 by default as a setting.
- E3: local settings JSON in the per-user data directory with typed accessors; the sync start date is such a setting.
  The accessor name is unknown.
- E2: repositories own their tables and use SQLAlchemy Core; unit tests use in-memory SQLite, so the idempotent
  re-import test (issue Test Conditions) runs against in-memory SQLite through child 3's import service.
- E14: child 4 registers one panel entry in `desktop/renderer/orders/sources.ts` plus its own component files.
- Unknown until children 1 and 3 merge: exact class and method signatures, whether `Order` has a currency and a review
  flag field, whether the import service is atomic (one transaction per call), the registry entry type. The plan must
  start with a contract-check task against the merged code and treat these as inputs, not assumptions.

### B4. Standard library seams

- `zipfile.ZipFile(io.BytesIO(data))` reads an archive wholly from memory; `ZipFile.namelist()`, `.infolist()`
  (`file_size` for the bomb guard), and `.read(name)` need no file. The repo already uses this exact pattern in
  `quicken_helper/legacy/qdx_probe.py` (`zipfile.ZipFile(io.BytesIO(data))`).
- `bytes.decode("utf-8-sig")` strips a BOM; `csv.DictReader(io.StringIO(text))` yields rows keyed by header (use
  `newline=""` semantics by passing the StringIO of the decoded text; embedded newlines in quoted fields are handled
  by `csv`). `csv.DictReader.fieldnames` gives the header for strict validation; a row with extra cells appears under
  the `restkey` and a short row has `None` values, both detectable.
- Folder seam: a small `ExportSource` Protocol (`entry_names() -> Sequence[str]`, `read(name: str) -> bytes`) with
  `ZipExportSource(data: bytes)` and `DirectoryExportSource(listing, reader)`, where the two filesystem calls
  (recursive listing and `read_bytes`) are injected callables in one thin module. Tests use a dict-backed fake; the
  thin module's defaults are covered by tests that monkeypatch `os.walk` and `pathlib.Path.read_bytes` at the import
  location, so no temporary file is created.

### B5. Privacy scanner

`scripts/privacy/rules.py` (CI job `Privacy scan`, `python -m scripts.privacy.check_private_data`, range and tree
modes). Rules relevant to fixtures:

- PRV001 user-profile path forms; PRV002 e-mail addresses outside `example.com`, `example.org`, `example.net`, and
  reserved TLDs; PRV005 `ddd-ddd-dddd` SSN form excludes only never-assigned ranges; PRV006 session links; PRV007 secrets.
- PRV003 flags a 13 to 19 digit run (optional space or hyphen separators) that starts with 2 to 6 and passes Luhn.
  PRV004 flags a standalone 9-digit run with an assigned prefix and valid ABA checksum.
- PRV009 flags files with the extensions `.csv`, `.xls`, `.xlsx`, `.xlsm`, `.qif`, `.qfx`, `.ofx`, `.qdx`, `.qbo`
  outside `tests/fixtures/synthetic/`. In-memory fixtures in `.py` and `.ts` files avoid it; a committed CSV must
  live under that folder (the issue prefers in-memory bytes, so none is planned).
- PRV010 flags `- Author: ` lines under `.dev/` unless the value is `repository owner`. PRV011 and PRV012 (owner
  patterns, commit identity) are in `scripts/privacy/scan.py`; their patterns are secret and not visible.

Fixture rules that keep the scan green: order ids use only the digits 0 and 1 in the form `111-0000000-0000001`
(no digit group begins with 2 to 6, no 9-digit run); tracking tokens such as `TBA000000000001` begin with letters;
addresses are `100 Example Road, Testville, ZZ 00000` or omitted; no payment digits; no e-mail except `@example.com`.

## Candidate Approaches

1. Pure parser plus thin I/O seams (selected): `ExportSource` Protocol with ZIP and directory implementations;
   header-validated CSV readers; a pure mapper from rows to the E6 model; a service that parses the whole export in
   memory, then makes one call to the child 3 import service. Aligns with `.claude/rules/general-code-change.md`
   (pure logic separate from I/O) and the `SidecarServices` seam pattern.
2. Streaming row-by-row import: reads each CSV and upserts per order as parsed. Lower memory, but a failure in a later
   row leaves earlier orders written, which breaks the "no partial write" criterion, and it cannot group a split order
   across files.

Rejected alternatives (brief): approach 2 (partial write, split-order grouping); trusting fixed column positions
(unsafe with two observed header generations); a pandas dependency (new dependency, not approved by E13).

Selected: approach 1. Memory is bounded by the export size, which is small for a personal order history.

## Behavior Semantics

- Success: every classified CSV validates and parses, rows are grouped by `Order ID` across all order-history files,
  orders on or after the sync start date are mapped and passed to the import service in one call, which upserts by
  (`amazon`, order id); the result reports counts.
- Failure, fail fast, nothing written: unreadable or corrupt archive; no order-history CSV found; a classified CSV
  whose header lacks a required column (error names the missing columns and the unexpected required-looking
  columns); an unparsable date, amount, or quantity (error names file, column, row number, not the value); a bad
  nested ZIP or one over the size bounds. Parsing finishes before any write, so the failure state equals the
  pre-import state.
- Ordering: validate headers of every classified file first, then parse rows, then filter by start date, then map,
  then charge derivation, then refund linking, then one import call.
- Cancellation: `check_cancelled(token)` between files and every N rows during parsing, and once immediately before
  the import call. The import call itself is not interrupted, which keeps the write atomic when the child 3 service is.
- Progress: `start(total=number of classified CSV entries, label="Reading Amazon export")`, `advance(1)` per file.
- Idempotence: re-import replaces the order content for the same key through child 3's upsert; charge and item
  collections are rebuilt deterministically from the rows (stable sort by ship date then row order), so identical
  input yields identical stored state.
- Date filter: compare the UTC calendar date of `Order Date` with the sync start date (inclusive).
- Returns: a return-request row marks the matching item returned (match `Order ID` plus `ASIN`; with two or more
  lines of the same ASIN in one order the match goes to the first unmarked line, in row order, per returned
  quantity). A refund row links to the returned item by `Order ID` plus `ASIN` when the file carries an ASIN;
  otherwise to the order's returned item when exactly one item is marked returned; otherwise to the order only, with
  flag `refund_unlinked`. A refund or return row whose order is absent (skipped by date or unknown) is counted as
  `orphan_refund_count`, not an error.

## Requirements Mapping

| Acceptance criterion (issue.md) | Design element |
|---|---|
| Adapter implements `OrderSourceAdapter`; reads ZIP or folder | `AmazonExportAdapter` over `ExportSource`; `ZipExportSource`, `DirectoryExportSource` |
| Documented columns parse with exact `Decimal`; non-USD flagged | `columns.py` (required and alias sets), `parsing.py` (`Decimal` only, `"1,016.38"` thousands handling), flag `non_usd_currency` |
| Per-shipment amounts become `OrderCharge` | `charges.py` shipment-key grouping (A4) |
| Returned items marked and linked | `returns.py` (A3 handling) |
| Orders before start date skipped | filter in `mapper.py` using the settings value passed in as a parameter |
| Idempotent re-import | child 3 import service; test against in-memory SQLite |
| Malformed or unexpected columns fail fast, no partial write | `errors.py` types, parse-all-then-write |
| Sidecar method with progress and cancellation | `orders.amazon.import` task (name proposed), schema, examples, tests |
| Panel registered, uses file-dialog bridge | `desktop/renderer/orders/amazon/` panel + one registry entry; `openFile` with ZIP filter |
| Synthetic in-memory fixtures | builder helpers in `tests/orders/adapters/amazon/` that return `bytes` |

## Testing Implications

- Python tests under `tests/orders/adapters/amazon/` mirror the module split: header validation (missing, unexpected,
  alias, BOM, quote-wrapped header), amount and date parsing (thousands comma, sentinel, negative discount, bad
  value), cancelled rows, shipment grouping and charge sums, reconciliation flag, return and refund linking, date
  filter boundary (the day before, the day of, the day after the start date), ZIP and nested ZIP and bomb guard,
  directory seam with fakes, cancellation, and an idempotence test against in-memory SQLite once child 3 exists.
- Sidecar tests: `tests/sidecar/test_sidecar_handlers_orders_amazon.py` with a fake `import_amazon_export`
  (rejection before the task starts for bad params, error mapping to -32004 with `data`, progress, cancel), plus
  updates to `tests/sidecar/sidecar_harness.py` (`D3_METHODS`) and `tests/sidecar/test_sidecar_contract.py`
  (`LONG_RUNNING`). TypeScript: `v1-methods.ts` entries, the contract fixture, panel tests with a fake bridge
  (`openFile` returning a ZIP path, task progress, cancel, error display).
- No temporary files, real waits, or network; all fixtures are `bytes` built in test helpers.
- Property test: `Decimal` parse round-trip for generated plain and comma-grouped amounts (`hypothesis`, allowed per
  owner memory entry "dev dependencies allowed"; confirm it is already a dev dependency in `pyproject.toml`).

## Numeric Derivation Evidence

Not applicable. No numeric count, enumeration, or population is proposed for a `spec.md` acceptance criterion.
Method counts are deliberately not asserted (see B1); child 3 also adds methods.

## Automation Feasibility

The user downloads the export manually from Amazon in a browser session: this is a human step outside the
application, by design (E7; Amazon requires an authenticated account and emails the link). The feature starts at the
point where a ZIP or folder already exists on disk. No step of this feature's build, test, or CI requires human
interaction: every test supplies synthetic bytes in memory, the sidecar and renderer tests use fakes for the file
dialog and the sidecar, and no Amazon login, network call, or download occurs. The only interactive moment at run
time is the user choosing the file in the open dialog, which is the feature's own input, not a build or test step.

## Recommendations

Module split under `quicken_helper/orders/adapters/amazon/` (each file well under 500 lines):

- `errors.py`: `AmazonExportError` (base, derives from `Exception`), `ExportLayoutError` (archive unreadable, no
  order-history file, nested-ZIP limit), `ExportHeaderError` (attributes `file_name`, `missing_columns`,
  `unexpected_columns`), `ExportValueError` (attributes `file_name`, `column`, `row_number`; no cell value).
- `source.py`: `ExportSource` Protocol, `ZipExportSource`, `DirectoryExportSource`, and the injected listing and read callables.
- `columns.py`: the required-column set, the two alias pairs, and `classify_csv(header) -> FileKind`
  (`ORDER_HISTORY`, `REFUND`, `RETURN_REQUEST`, `DIGITAL`, `UNKNOWN`).
- `parsing.py`: pure functions `parse_amount`, `parse_timestamp`, `parse_quantity`, `read_rows` (BOM, header validation).
- `mapper.py`: rows to `Order` and `OrderItem`, start-date filter, cancelled handling, flags.
- `charges.py`: shipment grouping and `OrderCharge` derivation (A4).
- `returns.py`: return and refund linking (A3, Behavior Semantics).
- `adapter.py`: `AmazonExportAdapter(OrderSourceAdapter)` and the orchestrating function, the only module that takes
  the progress reporter, cancellation token, and import service.
- Sidecar: `quicken_helper/sidecar/handlers_orders_amazon.py` with `AMAZON_ORDER_HANDLERS`, merged in
  `dispatcher.py`; new `SidecarServices.import_amazon_export`; method `orders.amazon.import` with params
  `{ "path": string }` (a ZIP or a folder path, decided by the source factory) and a `finished_result` of counts and
  `ignored_files`; errors: `AmazonExportError` to -32004 with `data` `{ "detail", "file", "missing_columns",
  "unexpected_columns", "row" }` (only the fields that apply), `OSError` to -32003 through the existing mapping.
- Header validation: exact-set check of the required columns after BOM and whitespace trimming and a
  case-sensitive comparison; the error lists every missing required column and every header present that is neither
  required, optional-known, nor an alias, so a drift is reported in one message. Unknown extra columns are not an
  error by themselves when all required columns are present (Amazon adds columns), but they are listed in the
  result as `unrecognized_columns`.
- Charge derivation: A4 steps 1 to 5. Return linking: A3 handling.
- Desktop: ZIP-only panel through the unchanged `openFile` bridge with a ZIP filter; panel files
  `desktop/renderer/orders/amazon/` (component, state reducer, API adapter), one entry in `sources.ts`.
- Privacy by construction: never persist addresses or payment digits; errors and logs carry no cell values.

## Open Questions

Each is decided conservatively so planning can proceed; "child 3" items are to be confirmed against the merged code.

1. Exact US header set and file names are unverified. Decision: strict required-column validation with the two aliases
   in A2, classification by header, ignoring unknown files, and a single message listing all differences.
2. Nested ZIP. Decision: support one nested level with size and count bounds.
3. Folder selection in the panel. Decision: ZIP only through the existing bridge in this feature; the Python adapter
   and the sidecar method accept a folder path, covered by tests with a fake listing. Adding a directory option to the
   dialog bridge is a separate additive change, not made here.
4. Does child 3's `Order` carry currency and review flags? Decision: assume `currency` and a `review_flags` tuple;
   if absent, ask child 3 to add them, otherwise skip non-USD orders and return flags only in the import result.
5. Is the child 3 import call atomic? Decision: require it; if it is not, the adapter wraps nothing and the plan adds
   a task to make it a single transaction in child 3's repository before this feature merges.
6. Matcher window versus ship-date charges (A4) and the UTC-versus-local order date: Decision: the adapter supplies
   `charge_date` (earliest ship date) and the UTC order date unchanged, and this research asks child 3 to key its
   window on the charge date when known and to allow a one-day tolerance before the order date.
7. Digital and Cart History files: Decision: classified and reported as ignored, not parsed.
8. `TaskMethod` closed union in `desktop/renderer/merge/useSidecarTask.ts`: Decision: extend it by one literal in this
   feature unless child 3 generalizes it first; the plan checks the merged state.
9. Method name `orders.amazon.import` and param name `path`: proposed; adjust if child 3 sets a naming pattern for
   `orders.*` methods.

## Pre-Mortem

- Review checklists: a reviewer could find error messages or logs that echo a cell value, a card digit, or an address,
  or a docstring missing Args/Returns/Raises on a private helper, or loop and branch comments absent. Mitigation: a
  test asserts that no error message contains a sentinel cell value planted in the fixture; the plan carries the
  `self-explanatory-code-commenting` checklist per task.
- Coverage: per-file floors of 85% line and 75% branch apply to every new module; the thin filesystem module and the
  dispatcher edit are the likely shortfalls (default callables only run in production). Mitigation: monkeypatch tests
  of `os.walk` and `Path.read_bytes`; run the per-file coverage read of each touched file from the JSON report before
  and after.
- Mirror parity: the new method must appear in the schema, both examples sets, the handshake example, `MethodMap`,
  `methodNameRecord`, `D3_METHODS`, and `LONG_RUNNING`; a missed copy fails a contract test. Mitigation: one task adds
  all of them together with the Python and TypeScript contract updates. Not applicable to the bundle copies of
  `.claude` or `.agents` files: this feature edits none.
- File size: `dispatcher.py`, `context.py`, `v1-methods.ts`, and `useSidecarTask.ts` are shared files that grow
  slightly; none is near the 500-line guidance as far as observed, but this was not measured. Mitigation: the plan
  measures logical lines before editing and puts new logic in new modules only.
- Test isolation: archive and CSV fixtures can tempt a `tmp_path` or a committed sample file, and `os.walk` tests
  can read the real tree. Mitigation: bytes built in helpers, monkeypatched seams, and a test that the directory
  source is never given a real path.
- CI-only behavior: Windows CI (`quality-checks7 / Code Quality & Tests (3.13)`, `desktop / TypeScript toolchain`)
  runs path-separator-sensitive code; ZIP member names always use `/`, and a folder listing returns `os.sep`
  separators. Mitigation: normalize every entry name to `/` in `source.py` and test both forms. The `Privacy scan`
  job runs the tree scan: fixture digits follow the B5 rules.
- Evidence: Amazon header facts are unverified, so a later review could call the mapping unsupported. Mitigation: the
  plan records each assumed column as an assumption in `spec.md`, the header-validation tests pin them, and the
  evidence note states that no real export was used; evidence files live under `<FEATURE>/evidence/<kind>/`.
