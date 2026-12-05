# order-model-matcher — Spec

- **Issue:** #64
- **Parent (optional):** epic all-in-one-helper (#62), child 3 of 8, wave 1, complexity C3; integration branch `epic/all-in-one-helper-integration`
- **Owner:** repository owner
- **Last Updated:** 2026-12-03
- **Status:** Draft
- **Version:** 1.0
- **Work Mode:** full-feature
- **Research:** `.dev/active/0064-order-model-matcher/research/2026-12-03T17-08-order-model-matcher-research.md`
- **Binding epic decisions:** E1, E2, E3, E6, E12, E13, E14 and the Owner Rules in `.dev/epics/all-in-one-helper/epic.md`

## Overview

The all-in-one helper epic needs one retailer-neutral representation of itemized orders and a deterministic way to pair each order's charges and refunds with the Quicken transactions that paid for them. Children 4 to 7 consume the model, the adapter interface, the persisted matches, and the Orders view registry that this child defines.

This feature adds:

- the package `quicken_helper/orders/`: the order model with construction invariants, the `OrderSourceAdapter` protocol, the `TransactionSource` protocol with a QIF implementation, the order import service, the persistence tables, migrations, and repository classes;
- the package `quicken_helper/orders/matching/`: pure matching logic and a service that persists its results;
- sidecar methods `orders.list`, `orders.get`, `orders.match.run`, `orders.match.list`, `orders.match.pair`, and `orders.match.unpair`, with schemas, examples, and contract tests on the Python and TypeScript sides;
- the renderer folder `desktop/renderer/orders/`: an Orders view and the source registry `desktop/renderer/orders/sources.ts`, shipped empty.

## Scope

- New Python package `quicken_helper/orders/` and subpackage `quicken_helper/orders/matching/` with the module set of OM1.
- New sidecar modules `quicken_helper/sidecar/handlers_orders.py` and `quicken_helper/sidecar/payloads_orders.py`; modified `quicken_helper/sidecar/context.py` (injectable orders service) and `quicken_helper/sidecar/dispatcher.py` (merge of `ORDERS_HANDLERS`).
- Contract additions under `contracts/sidecar-protocol/v1/`: method schemas, examples, and additive `$defs` in `common.schema.json`.
- TypeScript: `desktop/shared/protocol/v1-methods.ts` (method map entries and payload types), new `desktop/renderer/orders/` files, and modified `desktop/renderer/app.tsx` and `desktop/renderer/merge/useSidecarTask.ts`.
- Tests mirrored under `tests/orders/`, `tests/orders/matching/`, `tests/sidecar/`, and `tests/desktop/renderer/orders/`, plus updates of the existing count-pinning tests named in the research.
- `jest.config.cjs`: an `ordersProductionFiles` list following the existing per-feature lists.

## Non-Goals

- No retailer adapter. Amazon (child 4), Target, Walmart, and receipts (child 7) implement `OrderSourceAdapter` later and register their panels in the registry.
- No categorization (child 5) and no split building or review screen (child 6).
- No change to the QIF parser (`quicken_helper/data_model/qif_parsers_emitters/`) and no change to existing sidecar methods.
- No storage engine, connection, migration-runner, or settings-file implementation; those belong to child 1 (E2, E3).
- No new runtime dependency (E13). `sqlalchemy` arrives with child 1; `hypothesis` and `jsonschema` are already development dependencies.
- No bank-data adapter other than QIF (epic Non-Goals).
- No change to the spreadsheet Merge flow beyond widening the `TaskMethod` union in `useSidecarTask.ts`.

## Behavior

### Order model (`quicken_helper/orders/model.py`)

All types are frozen dataclasses with keyword-only construction. Every amount is `decimal.Decimal`. Sequences are tuples.

| Type | Field | Type | Meaning |
|---|---|---|---|
| `OrderItem` | `description` | `str` | Non-empty item text as given by the source. |
| | `quantity` | `Decimal` | Quantity; may be fractional (weighed goods). |
| | `unit_price` | `Decimal \| None` | `None` when the source omits it. |
| | `line_total` | `Decimal \| None` | Pre-tax line amount; `None` when omitted. |
| | `item_tax` | `Decimal \| None` | Tax attributed to the item; `None` when omitted. |
| | `returned` | `bool` | `True` when the item was returned. Default `False`. |
| `OrderCharge` | `amount` | `Decimal` | Positive charged amount (sign is applied only at matching). |
| | `charge_date` | `date \| None` | Date of the charge when known. Informational; not a window anchor (OD4). |
| `OrderRefund` | `item_position` | `int` | Zero-based index into `Order.items` of the returned item. |
| | `amount` | `Decimal` | Positive refunded amount. |
| | `refund_date` | `date \| None` | Refund date when known; window anchor (OD3). |
| `Order` | `retailer` | `str` | Non-empty retailer identifier, lowercase kebab-case (for example `example-retailer`). |
| | `order_id` | `str` | Non-empty order identifier as issued by the retailer. |
| | `order_date` | `date` | Order date. |
| | `items` | `tuple[OrderItem, ...]` | Item position is the tuple index. |
| | `charges` | `tuple[OrderCharge, ...]` | Per-shipment or per-payment charges; may be empty. Position is the tuple index. |
| | `refunds` | `tuple[OrderRefund, ...]` | May be empty. Position is the tuple index. |
| | `subtotal`, `tax`, `shipping`, `fees`, `discounts` | `Decimal \| None` | Non-negative; `None` means omitted. A known zero is `Decimal("0")`. `discounts` is subtracted (OD2). |
| | `total` | `Decimal \| None` | Non-negative order total; `None` when omitted. |
| | `charges_complete` | `bool` | Required, no default. `True` only when `charges` lists every payment against `total` (OD2). |
| | `unverified_checks` | `tuple[str, ...]` | Computed at construction (`init=False`): the sorted, de-duplicated names of every check that could not be evaluated because an operand was omitted. This is the explicit omitted-value flag. |

`OrderInvariantError(ValueError)` carries `check: str` (a check name from the table below) and `detail: str` (a message that names the field and position). Construction raises the first violation found in the table order below; evaluation stops there.

Construction rules (zero tolerance: every comparison is exact `Decimal` equality or ordering; no rounding and no tolerance band):

| Order | Check | Rule | Unverified when |
|---|---|---|---|
| 0 | (type) | Every amount field is a `Decimal`. A `float`, `int`, `str`, or `bool` raises `TypeError`, not `OrderInvariantError`. | never |
| 1 | `identity` | `retailer` and `order_id` are non-empty after `strip()`; every `description` is non-empty after `strip()`. | never |
| 2 | `finite` | Every known amount is finite (`NaN`, `sNaN`, and infinities are rejected). | never |
| 3 | `positivity` | `quantity > 0`; `unit_price`, `line_total`, `item_tax`, `subtotal`, `tax`, `shipping`, `fees`, `discounts`, `total` are `>= 0` when known; every charge and refund `amount > 0`. | never |
| 4 | `item_line_total` | `quantity * unit_price == line_total` for each item. | `unit_price` or `line_total` of any item is `None` |
| 5 | `items_subtotal` | `sum(item.line_total) == subtotal`. | any `line_total` or `subtotal` is `None` |
| 6 | `order_total` | `subtotal + tax + shipping + fees - discounts == total`. | any of the six operands is `None` |
| 7 | `charges_total` | `sum(charge.amount) == total` (an empty `charges` sums to zero). | `charges_complete` is `False` or `total` is `None` |
| 8 | `refund_item` | `0 <= item_position < len(items)`; the referenced item has `returned` `True`; the sum of refund amounts per item is `<= line_total + item_tax` of that item. | the bound only: that item's `line_total` or `item_tax` is `None` (position and `returned` are always enforced) |

A check listed as unverified is not evaluated and does not raise. An order with an empty `unverified_checks` has been verified by every check.

### Order source adapter (`quicken_helper/orders/adapter.py`)

```python
class OrderSourceAdapter(Protocol):
    @property
    def retailer(self) -> str: ...
    def read(
        self,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> Sequence[Order]: ...
```

- The adapter receives its input (file path, captured payload, pasted text) at construction; `read` takes no input argument.
- `read` returns `Order` objects whose `retailer` equals `adapter.retailer`. It raises `OrderInvariantError` (from model construction), `OSError` for input I/O, or `OrderSourceError(ValueError)` (with `detail: str`) for input that is not in the adapter's format. It calls `check_cancelled(cancellation)` between orders.
- `ProgressReporter`, `NULL_PROGRESS`, `CancellationToken`, and `check_cancelled` are the existing types of `quicken_helper/utilities/progress.py`.

### Transaction source (`quicken_helper/orders/transactions.py`, `quicken_helper/orders/qif_source.py`)

`SourceTransaction` (frozen):

| Field | Type | Source in `ITransaction` |
|---|---|---|
| `key` | `str` | `transaction_key(...)` below |
| `account` | `str` | `account.name` |
| `account_type` | `str` | `account.type` (for example `Bank`, `CCard`) |
| `date` | `date \| None` | `date`; `None` for the 1900-01-01 sentinel |
| `amount` | `Decimal` | `amount`, sign as written in the file |
| `payee` | `str` | `payee` |
| `check_number` | `str` | `action_chk` |
| `is_transfer` | `bool` | `holds_transfer(txn)` from `quicken_helper/controllers/transfer_guard.py` |

`TransactionLoad` (frozen): `transactions: tuple[SourceTransaction, ...]`, `errors: tuple[str, ...]`.

```python
class TransactionSource(Protocol):
    def read(
        self,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> TransactionLoad: ...
```

`transaction_key(account, account_type, txn_date, amount, payee, check_number, ordinal) -> str` is pure: the lowercase hexadecimal SHA-256 of the UTF-8 bytes of the fields joined by the unit separator `\x1f`, in that order, where text fields are `strip()`ped, the date is ISO `YYYY-MM-DD` (or the empty string for `None`), the amount is `format(amount.normalize(), "f")` (so `-12.50` and `-12.5` give one key), and `ordinal` is the zero-based occurrence index of the same six-field tuple among the transactions of one load, in source order. The key is stored only in the local database and in sidecar payloads; it is never committed.

`QifTransactionSource`:

- `QifTransactionSource.from_path(path, encoding="utf-8")` reads through `quicken_helper.controllers.qif_loader.load_transactions_with_stats`; `errors` is `ParseStats.errors`.
- `QifTransactionSource.from_transactions(txns: Sequence[ITransaction], *, lines_read: int)` wraps already-loaded transactions (the sidecar path, from `DataSession.qif_txns` and `DataSession.qif_stats`).
- When at least one line was read and no transaction was produced, `errors` contains `no_account_block: the QIF text holds no !Account block before its !Type register` (OD7). The parser is not changed.

### Import (`quicken_helper/orders/import_service.py`)

`OrderImportService(repository: OrderRepository, *, sync_start: date)` with `import_from(adapter, *, progress, cancellation) -> ImportSummary`.

- `ImportSummary` (frozen): `read_count`, `inserted_count`, `updated_count`, `unchanged_count`, `skipped_before_start_count`.
- An order with `order_date < sync_start` is skipped and counted in `skipped_before_start_count`; it is not written (OD8).
- An order whose `retailer` differs from `adapter.retailer` raises `OrderSourceError`; orders already upserted stay committed.
- Each remaining order is passed to `OrderRepository.upsert`, one transaction per order. Cancellation is checked between orders; orders already upserted stay committed.

### Persistence (`quicken_helper/orders/schema.py`, `migrations.py`, `repository.py`, `match_repository.py`)

Tables are SQLAlchemy Core `Table` objects registered as child 3 migrations in child 1's ordered migrations registry. Every money column uses child 1's money type (`NUMERIC` on PostgreSQL, decimal text on SQLite, read back as `Decimal`).

| Table | Columns | Constraints |
|---|---|---|
| `orders` | `id` integer PK; `retailer` text; `order_id` text; `order_date` date; `subtotal`, `tax`, `shipping`, `fees`, `discounts`, `total` money nullable; `charges_complete` bool; `unverified_checks` text (comma-joined names); `content_hash` text; `imported_at` timestamp | unique (`retailer`, `order_id`) |
| `order_items` | `order_pk` FK; `position` int; `description` text; `quantity` money; `unit_price`, `line_total`, `item_tax` money nullable; `returned` bool | unique (`order_pk`, `position`) |
| `order_charges` | `order_pk` FK; `position` int; `amount` money; `charge_date` date nullable | unique (`order_pk`, `position`) |
| `order_refunds` | `order_pk` FK; `position` int; `item_position` int; `amount` money; `refund_date` date nullable | unique (`order_pk`, `position`) |
| `order_matches` | `order_pk` FK; `target_kind` text (`charge`, `refund`, `implied`); `target_position` int; `transaction_key` text; `account` text; `transaction_date` date; `transaction_amount` money; `status` text (`auto`, `manual`) | unique (`transaction_key`); unique (`order_pk`, `target_kind`, `target_position`) |
| `order_match_reviews` | `order_pk` FK; `target_kind`; `target_position`; `reason` text (`ambiguous`, `no_candidate`, `refund_date_unknown`); `candidate_keys` text (comma-joined, sorted) | unique (`order_pk`, `target_kind`, `target_position`) |
| `order_match_rejections` | `order_pk` FK; `target_kind`; `target_position`; `transaction_key` | unique (`order_pk`, `target_kind`, `target_position`, `transaction_key`) |

`content_hash` is the lowercase hexadecimal SHA-256 of a canonical JSON serialization of every `Order` field (amounts as `format(value, "f")`, dates as ISO text, `null` for `None`, keys sorted).

`OrderRepository(connection_provider, *, clock)` (constructor argument types are child 1's; `clock` supplies `imported_at`):

- `upsert(order) -> UpsertOutcome` where `UpsertOutcome` is `inserted`, `updated`, or `unchanged`:
  - no row for (`retailer`, `order_id`): insert the order and its child rows; `inserted`;
  - a row with an equal `content_hash`: no statement that writes is executed, `imported_at` is not changed; `unchanged`;
  - a row with a different `content_hash`: in one transaction, update the order row, replace its item, charge, and refund rows, delete its `auto` matches and its reviews, keep a `manual` match only when its target still exists with the same amount, and delete rejections whose target no longer exists; `updated`.
- `list_orders() -> tuple[Order, ...]` sorted by (`order_date`, `retailer`, `order_id`).
- `get_order(retailer, order_id) -> Order | None`.

`MatchRepository(connection_provider)`:

- `replace_auto_results(result: MatchResult)`: in one transaction, delete every `auto` match and every review, then insert the result's pairs as `auto` and its reviews. `manual` matches are kept.
- `pin(target, transaction)`: insert a `manual` match and delete any rejection of that (target, transaction key).
- `unpin(target)`: delete the target's match (either status) and insert a rejection of that (target, transaction key).
- `list_matches()`, `list_reviews()`, `list_rejections()`, sorted by (`retailer`, `order_id`, `target_kind`, `target_position`).

### Matching (`quicken_helper/orders/matching/`)

Pure entry point:

```python
def match_orders(
    orders: Sequence[Order],
    transactions: Sequence[SourceTransaction],
    *,
    sync_start: date,
    pinned: Sequence[PinnedPair] = (),
    rejections: Sequence[Rejection] = (),
) -> MatchResult: ...
```

Types: `TargetRef(retailer, order_id, kind, position)` with `kind` in `charge`, `refund`, `implied`; `MatchTarget(ref, expected_amount: Decimal, window_start: date | None)`; `PinnedPair(target: TargetRef, transaction_key: str)`; `Rejection(target: TargetRef, transaction_key: str)`; `MatchPair(target, transaction_key)`; `ReviewItem(target, reason, candidate_keys: tuple[str, ...])`; `MatchResult(pairs, reviews, excluded_before_start_count)`. `MATCH_WINDOW_DAYS = 5`.

Rules (each is a test target):

1. **Sync start exclusion.** An order with `order_date < sync_start` contributes no target and is counted in `excluded_before_start_count`. `sync_start` is a plain argument; the service reads it from child 1's settings accessor (default 2025-01-01).
2. **Targets.** Each `OrderCharge` is a `charge` target at its position. An order with no charges and a known `total > 0` has one `implied` target at position 0 with amount `total`. An order with no charges and `total` `None` or zero has no target. Each `OrderRefund` is a `refund` target at its position.
3. **Sign convention (OD1).** `charge_sign_amount(target)` is the one function that applies the sign: a `charge` or `implied` target expects the transaction amount `-amount`; a `refund` target expects `+amount`. This holds for `Bank` and `CCard` registers alike.
4. **Window.** A `charge` or `implied` target accepts transaction dates `order_date <= date <= order_date + 5 days`, inclusive at both ends (E6, OD4). A `refund` target accepts `refund_date <= date <= refund_date + 5 days` (OD3).
5. **Refund without a date.** A `refund` target whose `refund_date` is `None` gets the review reason `refund_date_unknown`, has no candidates, and is never auto-paired (OD3).
6. **Candidate edge.** A transaction is a candidate of a target when its amount equals the expected amount exactly, its date is not `None` and lies in the window, it is not a transfer, it is not in a pinned pair, and the (target, key) pair is not a rejection.
7. **Pinned pairs.** Targets and transactions of `pinned` pairs are removed from the input before rule 6 and are not reported in `pairs` or `reviews`.
8. **Component assignment.** Over the bipartite candidate graph, a connected component of one target and one transaction yields a `MatchPair`. Every target in any larger component gets the reason `ambiguous` with its own candidate keys, including several equal-amount targets of one order (OD5). A target without an edge gets `no_candidate`.
9. **Several charges per order.** An order may have several targets paired, each to a different transaction.
10. **Single use.** No transaction key appears in more than one pair, and no pair uses a key held by a pinned pair.
11. **Determinism.** The result is a pure function of its arguments and is equal for every permutation of `orders`, `transactions`, `pinned`, and `rejections`. `pairs` and `reviews` are sorted by (`retailer`, `order_id`, `kind`, `position`); `candidate_keys` are sorted.

`OrderMatchService(order_repository, match_repository, *, sync_start)` with `run(source: TransactionSource, *, progress, cancellation) -> MatchRunSummary`: loads orders, pinned pairs (`manual` matches), and rejections from the repositories; reads the source; calls `match_orders`; persists through `replace_auto_results`. It checks cancellation before persisting, so a cancelled run writes nothing. `MatchRunSummary`: `matched_count` (all pairs after the run, `auto` and `manual`), `ambiguous_count`, `no_candidate_count`, `refund_date_unknown_count`, `excluded_before_start_count`.

Manual operations on the service (OD6):

- `pair(target, transaction_key, transactions)`: valid only when the target exists, its order is not before `sync_start`, the target has no match, the key is in `transactions`, the transaction is not a transfer, the key is not used by any match, and the transaction amount equals `charge_sign_amount(target)` exactly. The date window does not apply. On success the pair is pinned as `manual` and the target's review is removed.
- `unpair(target)`: valid only when the target has a match; removes it and records a rejection, so later runs do not auto-pair the same (target, key).

Order match status (derived for `orders.list`): `excluded` when `order_date < sync_start`; otherwise `matched` when the order has at least one target and every target is paired; `partial` when some but not every target is paired; `review` when no target is paired and at least one target has a review; `unmatched` otherwise (no run yet, or no target).

## Protocol surface

All methods are additive under E12: no existing method changes, `PROTOCOL_VERSION` stays `"1.0"`, and the handshake `methods` list grows through the dispatcher table. Params objects reject unknown keys with -32602. Amounts are `decimal` strings from `common.schema.json`, serialized with `format(value, "f")` so no exponent text is produced. Dates are `date_or_null`. An order is identified by the two fields `retailer` and `order_id` (OD9). A target is identified by `retailer`, `order_id`, `target_kind`, and `target_position`. While a task is registered, every method below returns -32007 (existing busy gate).

| Method | Kind | Params | Result (`finished_result` for the task) | Error codes |
|---|---|---|---|---|
| `orders.list` | sync | `match_status?`: `matched` \| `partial` \| `review` \| `unmatched` \| `excluded` | `{ "orders": [orders_order_summary] }` | -32602, -32007 |
| `orders.get` | sync | `retailer`, `order_id` | `{ "order": orders_order_detail }` | -32602 (`reason: "unknown_order"`), -32007 |
| `orders.match.run` | task | `{}` | `task_ref`; finished: `{ matched_count, ambiguous_count, no_candidate_count, refund_date_unknown_count, excluded_before_start_count }` (integers) | -32002 (no QIF loaded), -32004 (`reason: "no_account_block"`), -32007; in `task.finished`: -32006, -32603 |
| `orders.match.list` | sync | `{}` | `{ "matches": [orders_match_row], "reviews": [orders_review_row], "candidates": [orders_candidate_transaction] }` | -32602, -32007 |
| `orders.match.pair` | sync | `retailer`, `order_id`, `target_kind`, `target_position`, `transaction_key` | `{ "matches": [orders_match_row] }` | -32002 (no QIF loaded), -32602 (`reason` one of `unknown_target`, `order_excluded`, `target_already_matched`, `unknown_transaction`, `transfer_transaction`, `transaction_in_use`, `amount_mismatch`), -32007 |
| `orders.match.unpair` | sync | `retailer`, `order_id`, `target_kind`, `target_position` | `{ "matches": [orders_match_row] }` | -32602 (`unknown_target`, `target_not_matched`), -32007 |

- `orders.match.run` and `orders.match.pair` read the transactions of the QIF loaded by `session.load_qif` through `QifTransactionSource.from_transactions`; there is no second file-loading method. The -32002 response uses the `data` form of the existing `match.transactions.run` precondition. The -32004 check runs synchronously before a task starts.
- `-32602` validation failures carry `data: { "param", "reason" }` in the existing `ParamReader` form.
- `orders.match.list` `candidates` holds, when a QIF is loaded, every loaded transaction that is not a transfer, has a date, is not used by a match, and whose amount equals the expected amount of at least one reviewed target; it is empty when no QIF is loaded.

Shared `$defs` added to `common.schema.json`:

- `orders_target_kind`: `charge` \| `refund` \| `implied`. `orders_match_status`: `matched` \| `partial` \| `review` \| `unmatched` \| `excluded`. `orders_transaction_key`: string, pattern `^[0-9a-f]{64}$`.
- `orders_order_summary`: `retailer`, `order_id`, `order_date`, `total` (`decimal` or `null`), `item_count`, `match_status`, `unverified_checks` (`string[]`).
- `orders_order_detail`: the summary fields plus `subtotal`, `tax`, `shipping`, `fees`, `discounts` (`decimal` or `null`), `charges_complete`, `items` (`[{ position, description, quantity, unit_price, line_total, item_tax, returned }]`), `charges` (`[{ position, amount, charge_date }]`), `refunds` (`[{ position, item_position, amount, refund_date }]`), `matches` (`[orders_match_row]`), `reviews` (`[orders_review_row]`).
- `orders_match_row`: `retailer`, `order_id`, `target_kind`, `target_position`, `transaction_key`, `account`, `transaction_date`, `transaction_amount`, `status` (`auto` \| `manual`).
- `orders_review_row`: `retailer`, `order_id`, `target_kind`, `target_position`, `expected_amount`, `reason` (`ambiguous` \| `no_candidate` \| `refund_date_unknown`), `candidate_keys` (`orders_transaction_key[]`).
- `orders_candidate_transaction`: `transaction_key`, `account`, `date`, `amount`, `payee`.

Examples (synthetic; files under `contracts/sidecar-protocol/v1/examples/`): one `.request.json` and one `.response.json` per method and `orders.match.run.finished.json`. Example values use retailer `example-retailer`, order identifiers such as `SYN-ORDER-0001`, dates in 2025, round amounts such as `"40.00"`, account names `Checking` and `Card`, payee `Synthetic Store`, and letter-only hexadecimal keys (for example `ab` repeated to 64 characters) so that no digit run appears.

Request example (`orders.match.pair`):

```json
{"jsonrpc":"2.0","id":7,"method":"orders.match.pair","params":{"retailer":"example-retailer","order_id":"SYN-ORDER-0001","target_kind":"charge","target_position":0,"transaction_key":"abababababababababababababababababababababababababababababababab"}}
```

Response example (`orders.match.pair`):

```json
{"jsonrpc":"2.0","id":7,"result":{"matches":[{"retailer":"example-retailer","order_id":"SYN-ORDER-0001","target_kind":"charge","target_position":0,"transaction_key":"abababababababababababababababababababababababababababababababab","account":"Card","transaction_date":"2025-03-04","transaction_amount":"-40.00","status":"manual"}]}}
```

Finished example (`orders.match.run`):

```json
{"jsonrpc":"2.0","method":"task.finished","params":{"task_id":"task-1","outcome":"succeeded","result":{"matched_count":1,"ambiguous_count":0,"no_candidate_count":0,"refund_date_unknown_count":0,"excluded_before_start_count":0}}}
```

TypeScript: `desktop/shared/protocol/v1-methods.ts` gains `MethodMap` entries and `methodNameRecord` keys for the methods above and the payload types mirroring the `$defs`. The renderer allowlist, main, and preload derive from `METHOD_NAMES` and need no edit.

### Orders view and source registry (`desktop/renderer/orders/`)

`sources.ts`:

```ts
export interface OrderSourcePanelProps { readonly onImported: () => void; }
export interface OrderSourceEntry {
  readonly id: string;     // unique, lowercase kebab-case, for example "example-export"
  readonly label: string;  // non-empty
  readonly Panel: (props: OrderSourcePanelProps) => ReactElement;
}
export function validateOrderSources(
  entries: readonly OrderSourceEntry[],
): readonly OrderSourceEntry[];
export const ORDER_SOURCES: readonly OrderSourceEntry[] = validateOrderSources([]);
```

- `validateOrderSources` returns its argument unchanged when valid and throws an `Error` naming the offending id for an empty or non-kebab-case id, an empty label, or a duplicate id.
- `ORDER_SOURCES` ships as the validated empty list. Children 4 and 7 each add one array entry and their own panel files.

`OrdersView` (`<section aria-label="Orders">`), props `{ sources?: readonly OrderSourceEntry[] }` with default `ORDER_SOURCES`; the prop exists for tests only and the application never passes it:

- calls `orders.list` on mount, after a match task finishes, and after a panel's `onImported`;
- renders an order table with columns order date, retailer, order identifier, total, and match status, and a detail pane filled from `orders.get` for the selected row;
- renders a "Run matching" button that starts `orders.match.run` through `createActionRunner` and `useSidecarTask`, disabled while a task runs;
- renders review rows from `orders.match.list` with a pair action (choose among `candidates` with an equal amount) and an unpair action for matched rows;
- renders a "Sources" region with one panel per entry, or the text "No order sources are registered." when the list is empty.

Supporting pure modules: `ordersReducer.ts` (view state) and `ordersFormat.ts` (row and status text). `OrdersView` is rendered by `App` inside the existing `MergeApiProvider`, so it reuses the existing status store and adds no status listener. `TaskMethod` in `useSidecarTask.ts` gains `"orders.match.run"`.

## Design Decisions

Planner decisions recorded for this child; each is decided and binding on the atomic plan.

- **OD1 Sign convention.** In both `Bank` and `CCard` registers, a charge is a negative QIF amount and a refund a positive QIF amount. This is the convention of the QIF data as parsed (the parser keeps the `T` value as written; repository tests represent a bank purchase as negative). The sign is applied only in `charge_sign_amount`, so a correction affects one function. The `CCard` case is not verified by a repository fixture and is recorded as a residual risk; owner confirmation from a private export is not required to proceed.
- **OD2 Discounts and partial payments.** `Order` gains `discounts: Decimal | None` and `charges_complete: bool`. `order_total` subtracts `discounts`; `charges_total` runs only when `charges_complete` is `True` and is otherwise listed in `unverified_checks`. This refines the E6 field list (E6 permits field refinement) and does not change any E6 rule. An order paid partly by gift card or points sets `charges_complete` to `False`.
- **OD3 Refund window.** A refund target's window runs from `refund_date` through `refund_date` + 5 days. A refund without a date gets `refund_date_unknown` and is never auto-matched. E6 states the window for charges only; this extends the same width to refunds.
- **OD4 Charge window.** The charge window stays anchored on the order date per E6, even when `charge_date` is known. A charge that posts later than 5 days after the order date falls into `no_candidate` review and is paired manually.
- **OD5 Equal-amount components within one order.** When several charges of one order fit several transactions, the component is flagged `ambiguous` and nothing is assigned, because E6 and the issue require flagging whenever several candidates fit. Only a component of one target and one transaction is auto-paired. The research's deterministic intra-order assignment (approach A step 3) is not adopted.
- **OD6 Manual pair constraints.** A manual pair requires an exact amount and sign match and an unused, non-transfer transaction. The date window does not apply, because a manual pair is an owner override of the window.
- **OD7 QIF without account blocks.** A QIF whose text yields no transaction because it has no `!Account` block is reported as the source error `no_account_block` (and as -32004 by `orders.match.run`). The parser is not changed.
- **OD8 Import filtering.** `OrderImportService` skips orders before `sync_start` and reports `skipped_before_start_count`; the matcher also excludes them (rule 1), so orders stored before a later change of the setting are still excluded.
- **OD9 Order identity in payloads.** Payloads identify an order by the two fields `retailer` and `order_id`, not a joined text key, so no separator character needs escaping.
- **OD10 Child 1 binding.** Child 3 consumes, as E2 and E3 state them, the storage interface (connection provider), the ordered migrations registry, the money column type, the in-memory SQLite engine for unit tests, and the typed settings accessor for the sync start date (default 2025-01-01). The exact child 1 symbol names are bound at execution time in a Phase 0 task that reads the merged child 1 code on `epic/all-in-one-helper-integration` and records them under `evidence/baseline/`. Only `repository.py`, `match_repository.py`, `migrations.py`, and the sidecar wiring import child 1. If child 1 provides no sync start accessor, child 3 registers the setting through child 1's settings mechanism as a refinement under E3.
- **OD11 Persistence of results.** The latest run's state is persisted (`order_matches`, `order_match_reviews`), not an event log. `manual` matches survive runs and re-imports whose target is unchanged; an unpair is remembered in `order_match_rejections`.
- **OD12 Transaction identity.** QIF has no identifier, so `transaction_key` is derived from content plus an occurrence ordinal. A positional index is not used because it is unstable across exports.
- **OD13 Module set.** `quicken_helper/orders/`: `__init__.py`, `model.py`, `invariants.py`, `adapter.py`, `transactions.py`, `qif_source.py`, `schema.py`, `migrations.py`, `repository.py`, `match_repository.py`, `import_service.py`. `quicken_helper/orders/matching/`: `__init__.py`, `targets.py`, `candidates.py`, `assign.py`, `service.py`. Sidecar: `handlers_orders.py` (`ORDERS_HANDLERS`), `payloads_orders.py`. Order readers and serializers do not go into `payloads.py`, which is near the 500-line guidance tier.

## Constraints

- Pyright strict with 0 errors; Black and Ruff clean; no suppression outside `.claude/rules/python-suppressions.md`. SQLAlchemy Core rows are mapped through small typed helpers.
- Per-file coverage of line >= 85% and branch >= 75% (`CLAUDE.md` `## Coverage Thresholds`) for every new or modified Python and TypeScript production file; no production file is excluded from measurement.
- File size: each new file is planned at or below 500 lines; `config/file-size-baseline.json` is not edited.
- Tests: no temporary files, no database file, no real waits, no network, no subprocess. Repository tests use child 1's in-memory SQLite engine with a new engine per test; PostgreSQL variants are marked `integration` and run in CI only (pending integration CI). QIF input is inline text through a patched `quicken_helper.controllers.qif_loader.open_for_read`. The clock for `imported_at` is injected. Hypothesis tests use `derandomize=True`, `database=None`, and `deadline=None`.
- Layer rules of `.dependency-cruiser.cjs`: `desktop/renderer/orders/` imports only renderer and shared modules.
- Privacy (Owner Rules): every example, fixture, schema example, test value, and evidence file is synthetic; no `.qif`, `.csv`, `.db`, or `.sqlite` file is committed; order identifiers are non-numeric (`SYN-ORDER-0001`); transaction keys in examples contain no digit runs. The `Privacy scan` CI job stays green (pending integration CI).
- Fast mode (epic manifest `fast_mode: true`, `child_ci: integration_only`): this child opens no pull request and has no per-child CI run; every statement that depends on CI is verified on the integration pull request into `main` and is marked (pending integration CI). No acceptance criterion below depends on CI; each is verified by local evidence.
- E13: no new runtime dependency is added by this child.
- Evidence is written under `.dev/active/0064-order-model-matcher/evidence/<kind>/`.

## Risks

- **Credit-card sign (OD1).** If a Quicken `CCard` export records charges as positive, every `CCard` charge falls into `no_candidate`. Impact is limited to review volume; the correction is in `charge_sign_amount`.
- **Child 1 symbol drift (OD10).** Child 1 is prepared concurrently. Mitigated by the Phase 0 binding task and by confining child 1 imports to the files named in OD10.
- **Pinned counts in existing tests.** Several tests pin the method, renderer-allowlist, schema-file, and sidecar-module counts (research Summary item 3). They are updated in the same task as the method additions, with values recounted in Phase 0 against the integration branch, because child 1 may also add methods or modules.
- **Transaction-key stability.** An edit in Quicken of a field in the key, or a reordering of identical transactions, changes a key; the affected `manual` match then no longer resolves to a loaded transaction and its target is reported unmatched by the next run. Documented, not mitigated.
- **Late-posting charges (OD4).** Charges posting after the window go to review; the review volume is visible through `no_candidate_count`.
- **Orders without targets.** An order without charges and without a total has no target and shows `unmatched`; the detail pane shows its omitted values.
- **Frozen sidecar build.** `Desktop packaging smoke` must still pass the handshake with the new modules importing `sqlalchemy`; the bundling belongs to child 1 (pending integration CI).

## Acceptance Criteria

- [x] `Order`, `OrderItem`, `OrderCharge`, and `OrderRefund` are frozen dataclasses in `quicken_helper/orders/model.py` with the fields and types of the Behavior table, including `discounts`, `charges_complete`, and the computed `unverified_checks`.
- [x] Constructing an order with a `float`, `int`, `str`, or `bool` amount raises `TypeError`, and a test covers each amount field kind (item, charge, refund, order).
- [x] Each check `identity`, `finite`, `positivity`, `item_line_total`, `items_subtotal`, `order_total`, `charges_total`, and `refund_item` has tests for a passing order, a violating order that raises `OrderInvariantError` with that `check` name, and, where the table defines one, an omitted operand that lists the check in `unverified_checks` instead of raising.
- [x] A test asserts zero tolerance: an order that is consistent except for a difference of `Decimal("0.01")` in one amount raises `OrderInvariantError`.
- [x] A Hypothesis property asserts that a generated consistent order constructs with an empty `unverified_checks`, and that perturbing any single amount of it by `Decimal("0.01")` raises `OrderInvariantError`.
- [x] `charges_total` is evaluated only when `charges_complete` is `True` and `total` is known; a test shows a partially paid order with `charges_complete` `False` constructs and lists `charges_total` in `unverified_checks`.
- [x] `OrderSourceAdapter`, `OrderSourceError`, `TransactionSource`, `TransactionLoad`, and `SourceTransaction` are defined as specified, and a test-only fake adapter and fake source satisfy the protocols under Pyright strict.
- [x] `transaction_key` is a pure function with tests for equal keys under `-12.50` and `-12.5`, distinct keys for each differing field, distinct ordinals for identical tuples, and a 64-character lowercase hexadecimal result.
- [x] `QifTransactionSource.from_path` reads inline QIF text through a patched `open_for_read` and maps account, account type, date, amount, payee, check number, and transfer status; the sentinel date maps to `None`.
- [ ] `QifTransactionSource` reports `no_account_block` in `errors` for non-empty QIF text without an `!Account` block, and the QIF parser module is unchanged on the branch.
- [x] Child 3's tables are registered through child 1's migrations registry, and a test applies the migrations to an in-memory SQLite engine and finds every table and unique constraint of the persistence table.
- [x] `OrderRepository.upsert` returns `inserted` for a new (`retailer`, `order_id`), `unchanged` with no write and an unchanged `imported_at` for identical content, and `updated` with replaced child rows for changed content; money values read back as equal `Decimal` values.
- [x] Importing the same adapter output twice through `OrderImportService` yields only `unchanged` outcomes on the second import, and orders before `sync_start` are counted in `skipped_before_start_count` and not written.
- [x] An updated order loses its `auto` matches and reviews, keeps a `manual` match whose target is unchanged, and drops a `manual` match whose target was removed.
- [x] `charge_sign_amount` returns the negated amount for `charge` and `implied` targets and the positive amount for `refund` targets, with a test for a `Bank` and a `CCard` transaction of each kind.
- [x] Matcher tests show a charge pairs with a transaction dated on the order date and on the order date + 5 days, and does not pair with one dated the day before or the order date + 6 days.
- [x] Matcher tests show a refund pairs within `refund_date` through `refund_date` + 5 days, a refund without a date is reported `refund_date_unknown` and not paired, and a refund does not pair with a negative transaction.
- [x] Matcher tests show an amount differing by `0.01`, a transfer transaction, a sentinel-dated transaction, and a rejected (target, key) are never candidates.
- [x] A matcher test pairs several charges of one order with distinct transactions, and a test with several equal-amount charges of one order fitting several transactions reports each charge `ambiguous` and pairs none.
- [x] A matcher test with one transaction fitting targets of different orders reports each target `ambiguous` with the shared candidate key, and a target with no candidate is reported `no_candidate`.
- [x] An order with no charges and a known positive total produces an `implied` target that pairs by the charge rules.
- [ ] Orders dated before `sync_start` produce no pair and no review and are counted in `excluded_before_start_count`; a test covers the default 2025-01-01 through the service's settings binding.
- [x] Hypothesis properties over generated orders and transactions assert: the result is equal under permutation of every input sequence; no transaction key appears twice among pairs and pinned pairs; every pair has the exact sign-adjusted amount and a date in its window; no target of an order before `sync_start` appears; every target with more than one candidate is in `reviews` as `ambiguous`; and every pinned pair's target and key are absent from the result.
- [x] `OrderMatchService.run` persists pairs as `auto` and reviews through `MatchRepository.replace_auto_results`, keeps `manual` matches across runs, and writes nothing when cancelled before persisting.
- [x] Manual `pair` accepts a transaction outside the date window with an exact amount and sign, rejects each failure reason listed for `orders.match.pair`, and `unpair` records a rejection so the next run does not auto-pair that (target, key).
- [ ] `orders.list` returns order summaries with the derived `match_status`, filters by `match_status`, and its schema, request example, and response example validate in the Python and TypeScript contract tests.
- [ ] `orders.get` returns the order detail for a known (`retailer`, `order_id`) and -32602 with `reason` `unknown_order` otherwise, with schema, examples, and contract tests on both sides.
- [ ] `orders.match.run` returns a `task_ref`, finishes with the specified counts, returns -32002 without a loaded QIF and -32004 `no_account_block` before any task starts, and finishes `cancelled` with -32006 on a mid-run cancel; schema, request, response, and finished examples validate on both sides.
- [ ] `orders.match.list` returns matches, reviews, and candidates as specified, with schema, examples, and contract tests on both sides.
- [ ] `orders.match.pair` and `orders.match.unpair` apply the manual rules and return the updated matches, with each -32602 reason produced by a tested path, and schema, examples, and contract tests on both sides.
- [ ] `system.handshake` lists `orders.list`, `orders.get`, `orders.match.run`, `orders.match.list`, `orders.match.pair`, and `orders.match.unpair` in sorted `methods`, `protocol_version` remains `1.0`, and every pre-existing method schema and example file is unchanged on the branch.
- [ ] Every amount in an order payload is a string matching the `decimal` pattern of `common.schema.json`, including a value whose `str()` form would use an exponent.
- [ ] The count-pinning tests named in the research (`test_contract_completeness`, `test_handshake_lists_sorted_d3_methods`, `test_sidecar_modules_import_no_network_or_schema_module`, `v1-methods.test.ts`, `channels.test.ts`) and the `D3_METHODS` and `LONG_RUNNING` lists are updated to include the new methods and modules, and they pass.
- [ ] `OrdersView` tests with `FakeQuickenHelperApi` show the order table with match status, the detail pane from `orders.get`, a "Run matching" action that starts `orders.match.run` and refreshes the list on `task.finished`, and pair and unpair actions on review rows.
- [ ] `App` renders `OrdersView` inside `MergeApiProvider`, and `tests/desktop/renderer/app.test.tsx` still observes the same number of status listeners as before the change.
- [ ] `ORDER_SOURCES` in `desktop/renderer/orders/sources.ts` is empty, `validateOrderSources` rejects an empty id, a non-kebab-case id, an empty label, and a duplicate id, and `OrdersView` renders one panel per entry of an injected test list and the empty-registry text for the shipped list.
- [ ] `npm run lint:arch` passes with the new `desktop/renderer/orders/` files.
- [ ] Every new or modified Python production file meets line >= 85% and branch >= 75% coverage read per file from `artifacts/python/coverage.json`, every new or modified TypeScript production file meets the same thresholds in the Jest per-file gate, and no production file is excluded from measurement.
- [ ] No runtime dependency is added to `pyproject.toml` or `package.json` by this child.
- [ ] The privacy scan (`python -m scripts.privacy.check_private_data`) passes in `range` and `tree` modes on the branch, and no `.qif`, `.csv`, `.db`, or `.sqlite` file is added.
- [ ] No test creates a temporary file or database file, sleeps, waits on a real timer, opens a network connection, or starts a subprocess.

## Traceability to Epic Decisions

| Epic decision | Spec sections | Acceptance criteria topics |
|---|---|---|
| E1 Package layout | Scope; OD13 | module set under `quicken_helper/orders/` and `orders/matching/`; pure matching separate from I/O |
| E2 Storage layer (consumed) | Persistence; OD10, OD11 | migrations registered; repository classes; in-memory SQLite tests; money as `Decimal` |
| E3 Settings (consumed) | Matching rule 1; OD8, OD10 | sync start default 2025-01-01 through the settings accessor |
| E6 Order model and matcher | Order model; Matching; OD1 to OD9 | invariants; window; several charges; ambiguity flagged; idempotent upsert; sync start exclusion |
| E12 Sidecar protocol | Protocol surface | additive methods; schemas, examples, contract tests on both sides; `protocol_version` `1.0`; `TaskRunner` task |
| E13 Dependencies | Non-Goals; Constraints | no new runtime dependency |
| E14 Desktop views | Orders view and source registry | Orders view; empty registry; registration tests |
| Owner Rules | Constraints | synthetic data; privacy scan; exact decimals; per-file coverage; no temporary files |
