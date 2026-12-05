# split-builder-review-screen — Spec

- **Issue:** #68
- **Parent (optional):** epic #62 (all-in-one-helper), child 6, wave 3, complexity band C3
- **Integration branch:** `epic/all-in-one-helper-integration`
- **Owner:** repository owner
- **Last Updated:** 2026-12-05
- **Status:** Draft (preparation)
- **Version:** 0.3 (upstream reconciliation)
- **Work Mode:** full-feature
- **Research record:** `.dev/active/0068-split-builder-review-screen/research/research.2026-12-03T17-10.md`

## Overview

A Quicken transaction from a multi-category merchant sits in one category even when the matched
retailer order holds items from several categories. After child 3 matches orders to transactions
and child 5 categorizes each item, nothing turns those item categories into Quicken splits whose
amounts sum exactly to the transaction amount, and the owner has no screen to review, correct, and
approve the result.

This child adds a pure split builder and a review store in `quicken_helper/splits/`, additive
sidecar methods, and a review view in `desktop/renderer/review/`.

Epic decisions implemented: E9 (splits and review), E12 (sidecar protocol additions), E14 (review
view under `desktop/renderer/review/`). Epic decisions consumed: E2 (storage, migrations, money
columns), E3 (settings), E6 (order model and matches), E8 (categorization results, flags,
record-correction API, refund category rule). This spec contradicts no epic decision; where it
refines a field, the refinement is stated as a planner decision (SB1 to SB28) below. The epic Owner
Rules are binding.

## Behavior

- A pure split builder turns one matched Quicken transaction, its order (or refund record), the
  item categorization results, and the item tag overrides into an ordered list of splits and a list
  of flag reasons. It reads no file, database, clock, or network.
- Default mode `per_category_tag` yields one split per (category, tag) group with the group's item
  names in the memo. Mode `per_item` yields one split per item. The mode is an E3 setting.
- Amounts are allocated in integer cents with a largest-remainder allocator and a fixed tie order,
  so split amounts sum exactly to the transaction amount, with the sign of the transaction.
- A transaction whose order data cannot reconcile exactly is flagged with a reason code and
  receives no splits. A transaction with an uncertain but reconcilable result receives splits and
  is flagged for review. No prompt blocks processing (Owner Rules).
- Built splits, the items behind each split, item tag overrides, and the review state (pending,
  flagged, approved) are stored in tables registered by this child's own E2 migration.
- The review view lists one row per transaction, flagged rows first, expandable to splits and
  items, with approve-one, approve-all-unflagged, a per-item category edit that records an E8
  manual correction, and a per-split tag edit.
- Nothing is exported to Quicken in this epic (held child 9).

## Planner Decisions

Each decision is a fixed rule for this child. Section references point to the research record.

### Allocation

- **SB1 Integer-cent largest-remainder allocator.** `allocate_cents(total, weights, order_keys)`
  converts nothing itself; callers pass integer cents. It allocates `abs(total)` by the Hamilton
  (largest-remainder) method: `W = sum(weights)` with non-negative weights; when `W == 0`, every
  weight is treated as 1; `floor_i = abs_total * w_i // W`, `rem_i = abs_total * w_i % W`; the
  leftover cents go one each to the shares with the largest `rem_i`, ties broken by ascending
  `order_keys`. For item-level allocations the order key is (order-line sequence, `item_key`); for
  group-level allocations it is the ordinal (category, tag) key. The sign of `total` is applied to
  every share at the end. Rationale: exact sum, each share within one cent of its exact quota,
  deterministic, and independent of the `decimal` context precision (research section 4.1).
- **SB2 Cent conversion and exactness.** Every `Decimal` input is checked for sub-cent digits; an
  input with sub-cent digits flags `sub_cent_amount` and is not rounded. Exact inputs are converted
  to integer cents; outputs are converted back to `Decimal` with two places. Binary floating point
  never holds money.
- **SB3 Sign convention.** The builder works in positive magnitudes and applies the sign of the
  Quicken transaction amount to every split, so `sum(split amounts) == transaction amount` holds
  with the sign (purchases negative, refunds positive).
- **SB4 Item price and item tax.** Each merchandise item (a non-deposit item line, returned items
  included) keeps its own line total as reported by the adapter. An item with listed item tax keeps
  that tax ("as listed", E9).
- **SB5 Residual tax.** `R = order tax - sum(listed item tax)` is allocated with SB1 over the
  taxable set, weights equal to item line totals. Taxable set fallback chain: items with an explicit
  taxable flag when the E6 model provides one (assumption A4); otherwise items with listed tax
  greater than zero; when that set is empty, all merchandise items. A negative `R` is accepted only
  when its magnitude in cents does not exceed the number of items in the taxable set (per-item
  rounding); a larger negative residual flags `tax_inconsistent`.
- **SB6 Non-tax fees.** Each non-tax fee line is allocated separately with SB1 over the same taxable
  set and weights as residual tax ("allocated like tax", E9). Order-level discounts (negative fee
  lines) follow the same rule with their sign.
- **SB7 Shipping.** Shipping is allocated with SB1 over all merchandise items, taxable or not,
  weights equal to item line totals. Tax on shipping is already part of the order tax and follows
  SB5. Rationale: every shipped item incurs shipping, and the category definition has no shipping
  category.
- **SB8 Bottle deposits.** A deposit line linked to an item (assumption A4) is added to that item.
  An unlinked deposit is allocated like a fee (SB6) and the transaction is flagged
  `deposit_unlinked`; splits are still built.
- **SB9 Tips.** Tips are applied last. The whole tip goes to the (category, tag) group with the
  largest pre-tip amount after SB4 to SB8; ties are broken by the ordinal-smallest (category, tag)
  key. In `per_item` mode the tip is added to the item with the largest pre-tip amount inside that
  group, ties broken by the lowest order-line sequence.
- **SB10 Fee kinds unavailable (decision for O1).** When the E6 model provides no fee kinds, every
  charge line that is not tax and not shipping is treated as a non-tax fee (SB6), the tip and
  deposit rules are not applied, and the transaction is flagged `fee_kinds_unknown`; splits are
  still built.

### Reconciliation and flags

- **SB11 Zero-cent tolerance.** Every reconciliation check uses a tolerance of zero cents. A
  failed check flags the transaction and no splits are built (flag, never force). The check set:
  `subtotal == sum(item line totals)`; `total == subtotal + tax + shipping + sum(fees, tips,
  deposits)` (field names per assumption A4); a single-charge order's charge magnitude equals the
  order total; a multi-charge order's charges sum to the order total. Omitted operands (the
  merged order model stores only orders that pass every evaluated invariant): an omitted `tax`,
  `shipping`, `fees`, or `discounts` counts as zero; an omitted `subtotal` takes the sum of item
  line totals; an omitted item line total or order `total`, or a failed check after that
  substitution, flags `order_unreconciled` and no splits are built.
- **SB12 Flag reason codes.** Reasons that leave the transaction without splits:
  `order_unreconciled`, `charge_mismatch`, `multi_charge_unreconciled`, `tax_inconsistent`,
  `sub_cent_amount`, `missing_category` (an item without a categorization result), `zero_amount`
  (every split would be zero). Reasons that keep the built splits: `deposit_unlinked`,
  `charge_items_unknown`, `fee_kinds_unknown`, `category_field_too_long` (SB16),
  `item_low_confidence` and `item_review` (copied from E8 item flags, assumption A3). The codes are
  a closed string enumeration in Python and in the protocol schema. A flagged transaction without
  splits is never given splits by any path, including approval.
- **SB13 Multi-charge orders (E6 per-shipment charges).** The builder runs per matched transaction,
  that is, per charge. When the E6 model links each charge to its items (assumption A4, optional),
  the charge is built as a sub-order: its items plus SB1 shares of the order-level tax, fees, and
  shipping (weights: the sub-order's share of each base); the sub-order must equal the charge
  exactly, otherwise `multi_charge_unreconciled`. When charges are not linked to items and the
  order reconciles, the order-level amounts of the output units (groups in `per_category_tag` mode,
  items in `per_item` mode) are computed, the charge amount is allocated across them with SB1
  (weights: those amounts), and the transaction is flagged `charge_items_unknown`. Subset-sum
  assignment of items to charges is rejected (exponential and ambiguous; E6 forbids guessing).
- **SB14 Refunds.** A refund transaction matched to an E6 refund record receives splits in the
  categories of the returned items (E8). One returned item: one split for the full refund amount.
  Several: the refund amount allocated over the returned items by line total with SB1. The refund
  amount is used as-is, so a partial refund or a restocking fee still sums exactly. The original
  purchase keeps its returned items in its splits.

### Split output

- **SB15 Grouping, order, and zero splits.** `per_category_tag` mode: one split per (category, tag)
  group, amount equal to the sum of its items' allocated cents, splits ordered by the ordinal
  (category, tag) key. `per_item` mode: one split per item in order-line sequence. Split positions
  are assigned in output order starting at 0. A split whose amount is zero is dropped; its items
  stay visible in the item list. Output does not depend on the input order of items.
- **SB16 Memo rule.** A module constant `SPLIT_MEMO_MAX_LENGTH = 64` in `quicken_helper/splits/`
  holds the memo limit. The value is unverified and is to be confirmed by the owner's QIF
  split-import test that gates held child 9; a correction is a one-line change and a rebuild. The
  memo is built deterministically (research section 3):
  1. Item names in order-line sequence; each name has CR, LF, and tab replaced by a space, runs of
     whitespace collapsed, and ends stripped.
  2. `memo = "; ".join(names)`; when `len(memo) <= L`, it is used.
  3. Otherwise the largest `k >= 1` is chosen such that `"; ".join(names[:k]) + f" +{n - k} more"`
     has length `<= L`, and that string is used.
  4. When no `k` fits, `names[0][: L - len(suffix) - 3] + "..." + suffix` is used, with
     `suffix = f" +{n - 1} more"` (empty when `n == 1`).
  In `per_item` mode the memo is the item name passed through the same rule.
- **SB17 Category field length.** The QIF `S` value is `category` when the tag is empty and
  `category + "/" + tag` otherwise. When that value is longer than 40 characters
  (`SPLIT_CATEGORY_FIELD_MAX_LENGTH`), the transaction is flagged `category_field_too_long`; the
  category and tag are never truncated.
- **SB18 Stored split shape.** A split carries `category`, `tag` (empty string when none), `memo`,
  and `amount` (`Decimal`, two places), which is every field a QIF split line needs for the held
  return route (`QSplit` in `quicken_helper/data_model/q_wrapper/q_split.py`). The QIF `%` percent
  line is not used.

### Tags

- **SB19 Split-tag source.** Precedence for an item's tag: a manual item-level tag override set by
  a review edit; then a tag carried by the E8 categorization result when it carries one (assumption
  A3, optional); then none. In `per_category_tag` mode a split tag edit sets the override on every item
  of that split's group; in `per_item` mode on that item. The builder then regroups, so tags survive
  every rebuild. A tag edit does not create a learned rule (rationale: tags usually mark a
  purchase-specific purpose; E8 defines corrections as category corrections; see O3).
- **SB20 Tag validation.** A tag is stripped of surrounding whitespace; an empty tag clears the
  override. A tag containing `/`, `:`, or a control character is rejected with -32602, so emitted
  values stay parseable by this repository's QIF parser and do not collide with the subcategory
  separator. One tag per split.

### Review state

- **SB21 Review state model.** Each built transaction has `review_state` in {`pending`, `flagged`,
  `approved`} and a list of flag reasons. Transitions:

  | Event | From | To |
  |---|---|---|
  | build, input fingerprint new or changed, no flags | any | `pending` |
  | build, input fingerprint new or changed, any flag | any | `flagged` |
  | build, input fingerprint unchanged | s | s (no write) |
  | approve one | `pending` | `approved` |
  | approve one | `flagged` with splits | `approved` (reasons kept as history) |
  | approve one | `flagged` without splits | rejected with -32002 |
  | approve one | `approved` | `approved` (no change, row returned) |
  | approve all unflagged | `pending` | `approved` (other states untouched) |
  | edit item category | any | rebuild, then `pending` or `flagged` |
  | edit split tag | any | rebuild, then `pending` or `flagged` |

- **SB22 Input fingerprint and idempotency.** The build stores `input_fingerprint`, the SHA-256 of
  a canonical JSON of the inputs (transaction amount and sign, order items and amounts, categories,
  tags, split mode, `SPLIT_MEMO_MAX_LENGTH`). A rebuild with an equal fingerprint writes nothing and
  keeps the state, so `approved` survives a re-run of the build task. The splits of one transaction
  are replaced in one database transaction.
- **SB23 Category edit.** `review.items.set_category` calls the child 5 record-correction API
  (assumption A3), which makes the category a manual correction (highest E8 precedence, becomes a
  learned rule per E8) and clears that item's E8 flag, then rebuilds the transaction synchronously.
  An approved row returns to `pending` or `flagged` because its inputs changed. Category names are
  validated against the category list of assumption A5; until A5 is available, a non-empty string
  is required and the record-correction API is the validator.
- **SB24 List order.** Rows are ordered in Python: `flagged`, then `pending`, then `approved`;
  within a state by transaction date descending with undated rows after every dated row, then
  `transaction_key` ordinal ascending.
- **SB25 Clock.** `built_at` and `approved_at` (ISO 8601 UTC) come from an injected clock callable;
  production code under test reads no wall clock.

### Storage, settings, protocol, and view

- **SB26 Storage.** This child registers its own E2 migration (registration API per assumption A2)
  with tables `split_builds`, `split_lines`, `split_line_items`, and `split_item_tags` (shapes under
  Data & State). Money columns use the child 1 money type (NUMERIC on PostgreSQL, decimal text on
  SQLite, read back as `Decimal`). Access goes through the repository class `SplitReviewRepository`
  in `quicken_helper/splits/`, constructed over the child 1 engine or connection seam. The split
  mode is the E3 setting `splits.mode`, values `per_category_tag` (default) and `per_item`, read
  and written through the settings seam (`SidecarServices.read_settings` and `update_settings`).
- **SB27 Sidecar methods.** The methods in the API / CLI Surface table are added through a new
  handler module `quicken_helper/sidecar/handlers_review.py` exporting `REVIEW_HANDLERS`, merged
  into `Dispatcher.__init__` with one `**REVIEW_HANDLERS` entry. Additions are additive (E12): no
  existing method or existing schema definition changes and `PROTOCOL_VERSION` stays `1.0`. New
  shared definitions (`review_split`, `review_item`, `review_row`, `flag_reason`) are added in a
  new schema file `review.schema.json`; the split mode references the existing
  `common.schema.json#/$defs/splits_mode` instead of defining a second enumeration; the existing
  `common.schema.json` `$defs/split` is unchanged. Amounts are serialized with `format(value, "f")` after quantizing to two places so
  every amount matches `$defs/decimal`. Param readers and serializers live in a new module
  `quicken_helper/sidecar/payloads_review.py`, not in `payloads.py`.
- **SB28 Review view.** The view lives in `desktop/renderer/review/` (E14). It reuses `callMethod`,
  `MergeApiProvider`, `useMergeApi`, `useSidecarTask`, and `createActionRunner` from
  `desktop/renderer/merge/`; the only change in that directory is adding `"review.splits.build"`
  to the `TaskMethod` union in `useSidecarTask.ts`. `ReviewView` is mounted in
  `desktop/renderer/app.tsx` inside the existing `MergeApiProvider` with one import and one element.
  Rows are keyed by `transaction_key` and items by `item_key` (no index lookups). The renderer
  displays amounts as received strings and performs no arithmetic on money (no `Number(` or
  `parseFloat` of amounts). Controls are disabled while a task runs (the dispatcher returns -32007
  for non-control methods during a task).

## Upstream Assumptions

Children 1, 3, and 5 are prepared concurrently and are not merged. Each assumption is an assumed
interface; the executor reconciles it against the specs of children 1, 3, and 5 on
`epic/all-in-one-helper-integration` at execution time, records the reconciled names in the plan,
and adapts only the adapter code at the boundary of `quicken_helper/splits/` and
`handlers_review.py`. A reconciliation that changes a planner decision is raised as a deviation,
not applied silently.

- **A1 (child 1).** `SidecarServices` or `HandlerContext` gains a seam to the storage engine and
  the settings store; tests inject in-memory SQLite and an in-memory settings fake.
- **A2 (child 1).** A migration registration API with ordered version identifiers, a money column
  type mapping to NUMERIC or decimal text and reading back `Decimal`, and typed settings accessors.
- **A3 (child 5).** A categorization result per item with `category`, `flags` (low confidence,
  review), `source` (manual, learned, date rule, LLM), and an optional `tag`; a record-correction
  function taking (item description, merchant, category) and returning the updated result; a read
  API for results by item key.
- **A4 (child 3).** `Order`, `OrderItem` (stable `item_key` or line sequence, description,
  quantity, unit price, line total, optional item tax, returned flag, optional taxable flag), typed
  fee lines (kinds fee, tip, deposit, discount, with an optional item link for deposits),
  `OrderCharge` (amount, optional date, optional item keys), refunds linked to returned items, and a
  persisted match record carrying a stable `transaction_key`, the Quicken transaction amount, date,
  and payee.
- **A5 (child 2 or 5).** A list of valid category names for the category editor and for validating
  `review.items.set_category`.

### Upstream Reconciliation (2026-12-05)

A1 to A5 are resolved against the merged children on `epic/all-in-one-helper-integration`; the
record is `.dev/active/0068-split-builder-review-screen/evidence/other/upstream-reconciliation.2026-12-05T13-53.md`
(module and symbol names, O1 answers, counts, and the 14 plan conflicts with their resolution in
the plan). Decisions changed by the reconciliation:

- The split-mode values are the existing setting values `per_category_tag` and `per_item`.
- The order store does not record the bank payee. `review.splits.build` requires a loaded QIF file
  and returns -32002 with `data.required` `qif_loaded` otherwise (as `categorize.run` does); the
  build stores `transaction_date` (nullable) and `payee` from the loaded QIF transaction of the same
  `transaction_key`. The other review methods work without a loaded QIF.
- SB11 applies the omitted-operand rule stated there; SB24 orders undated rows after dated rows.
- Item keys are the categorizer `item_ref` and `refund_ref` strings, and the order-line sequence is
  the item position. The merged order model has only scalar `fees` and `discounts`, so the SB8, SB9,
  and SB13 linked-path inputs never occur in merged data and are exercised by synthetic tests only.
- The record-correction function does not clear the stored result flag; the build overlays the
  recorded corrections on the results, so a corrected item is unflagged after the rebuild (SB23).
- A storage outage maps to -32002 with `data.required` `storage`; -32003 applies to a failure of a
  ready database or an unreadable category definition.

## Open Questions

- **O1 (child 3): fee kinds, deposit links, taxable flag, charge-item links, stable key.** Decision
  for this epic: SB10 when fee kinds are absent; SB8 unlinked path when deposit links are absent;
  SB5 fallback chain when the taxable flag is absent; SB13 unlinked path when charge-item links are
  absent. A missing stable `transaction_key` blocks execution and is raised as a deviation.
- **O2: Quicken memo limit and multi-tag separator.** Decision: `SPLIT_MEMO_MAX_LENGTH = 64`
  (unverified) and one tag per split, both to be confirmed by the owner's QIF split-import test
  that gates held child 9.
- **O3 (child 5): learned tag rules.** Decision: a tag edit creates no learned rule (SB19); a tag
  carried by an E8 result is consumed when present.
- **O4: category name format.** Whether E4 category names (for example with `": "`) equal the
  Quicken category path strings used in `S` lines. Decision: the builder stores the category string
  exactly as the categorization result supplies it and applies SB17 to that string; conversion, if
  any, belongs to held child 9.
- **O5: zero-cent tolerance in practice.** Decision: tolerance is zero (SB11). A tolerance setting
  may be added later without changing the allocation rules.

## Inputs / Outputs

- Inputs: persisted E6 match records and orders (child 3), E8 categorization results (child 5),
  item tag overrides (this child), the E3 setting `splits.mode`, and sidecar requests from the
  renderer.
- Outputs: rows in the tables of SB26; sidecar responses and `task.progress` / `task.finished`
  notifications for the build task. No file output and no QIF output.
- Config keys and defaults: `splits.mode` = `per_category_tag`. Module constants
  `SPLIT_MEMO_MAX_LENGTH = 64` and `SPLIT_CATEGORY_FIELD_MAX_LENGTH = 40` are not user settings.
- Versioning and backward compatibility: protocol additions are additive and `protocol_version`
  stays `1.0`; storage changes are a new ordered migration that creates new tables and alters no
  existing table.

## API / CLI Surface

Sidecar methods (`<area>.<noun>.<verb>` naming; amounts are `common.schema.json#/$defs/decimal`
strings):

| Method | Kind | Params | Result |
|---|---|---|---|
| `review.splits.build` | task | `{transaction_keys?: string[]}` (omitted: every matched transaction) | immediate `{task_id}`; finished `{built, unchanged, flagged}` counts |
| `review.rows.list` | sync | `{}` | `{split_mode, rows: [review_row]}` |
| `review.rows.approve` | sync | `{transaction_key}` | `{row: review_row}` |
| `review.rows.approve_unflagged` | sync | `{}` | `{approved_count}` |
| `review.items.set_category` | sync | `{transaction_key, item_key, category}` | `{row: review_row}` |
| `review.splits.set_tag` | sync | `{transaction_key, position, tag}` | `{row: review_row}` |
| `review.settings.set_split_mode` | sync | `{split_mode}` | `{split_mode}` (the view then runs the build) |

- `review_row`: `transaction_key`, `date`, `payee`, `amount`, `review_state`, `flag_reasons`,
  `splits` (`review_split`: `position`, `category`, `tag`, `memo`, `amount`, `item_keys`), `items`
  (`review_item`: `item_key`, `description`, `category`, `amount`, `flags`).
- Errors: -32602 for malformed params (missing or extra properties, invalid tag characters per
  SB20, unknown split mode, empty category); -32002 `invalid_state` for an unknown
  `transaction_key`, `item_key`, or `position`, for approving a flagged row without splits, for
  `review.splits.build` without a loaded QIF (`data.required` `qif_loaded`), and for a storage
  outage (`data.required` `storage`); -32003 `io_error` for a failure of a ready database; -32007
  `busy` while the build task runs (existing gate).
- Build task: params and preconditions are validated synchronously; each transaction is built and
  persisted inside the task after `check_cancelled`, so a cancelled run leaves earlier transactions
  committed and consistent. Progress uses `ProgressReporter.start` and `advance` as in
  `handlers_match`.
- Examples use synthetic data only, for example payee `Example Store`, transaction key
  `txn-0001`, amount `-42.10`.
- Contracts: each method has `contracts/sidecar-protocol/v1/methods/<method>.schema.json`, request
  and response examples, and a `.finished.json` example for `review.splits.build`. Mirrors updated
  together: `desktop/shared/protocol/v1-methods.ts` (`MethodMap`, `methodNameRecord`),
  `tests/sidecar/sidecar_harness.py` (`D3_METHODS`), `tests/sidecar/test_sidecar_contract.py`
  (`LONG_RUNNING`, the schema-file count assertion, `drive_all_methods`), the TypeScript
  `methodFixtures` in `tests/desktop/contracts/protocol-v1.contract.test.ts`, and the method-count
  wording in the `dispatcher.py` docstrings. Counts are recomputed from the integration branch at
  execution time, because other children add methods concurrently.

## Data & State

- Builder input: one matched transaction (key, amount, date, payee), its order or refund record,
  per-item categorization results, item tag overrides, split mode. Output: ordered splits, per-split
  item allocations, flag reasons, input fingerprint.
- Invariants: for a transaction with splits, `sum(split.amount) == transaction amount` exactly;
  every split amount is non-zero and carries the transaction sign; each item allocation is within
  one cent of its exact quota per component; the same inputs yield the same output regardless of
  item input order; every memo length is at most `SPLIT_MEMO_MAX_LENGTH`.
- Tables (SB26):
  - `split_builds`: `transaction_key` TEXT primary key; `retailer` TEXT; `order_id` TEXT;
    `transaction_amount` money; `transaction_date` DATE NULL; `payee` TEXT; `split_mode` TEXT; `input_fingerprint` TEXT; `review_state` TEXT
    with a CHECK on the state values; `flag_reasons` TEXT (JSON array of codes); `built_at` TEXT;
    `approved_at` TEXT NULL.
  - `split_lines`: `transaction_key` foreign key to `split_builds` ON DELETE CASCADE; `position`
    INTEGER; `category` TEXT; `tag` TEXT NOT NULL DEFAULT `''`; `memo` TEXT; `amount` money;
    primary key (`transaction_key`, `position`).
  - `split_line_items`: `transaction_key`, `position`, `item_key` TEXT, `allocated_amount` money;
    primary key (`transaction_key`, `position`, `item_key`).
  - `split_item_tags`: `retailer`, `order_id`, `item_key`, `tag` TEXT, `updated_at` TEXT; primary
    key (`retailer`, `order_id`, `item_key`).
- Persistence: replace-per-transaction in one database transaction; no write when the fingerprint
  is unchanged; approve-all-unflagged is one update keyed on `review_state = 'pending'`.
- Migration or backfill: one new migration creating the tables; no backfill. Real data lives only
  in the user's local database (Owner Rules).

## Constraints & Risks

- Depends on child 3 and child 5, prepared concurrently and not merged; A1 to A5 are reconciled at
  execution time against their specs on the integration branch.
- Exact decimal arithmetic only; binary floating point never holds money in Python or TypeScript.
- No personal data in the repository; every fixture, example, and evidence file is synthetic, and
  the privacy scan (`scripts/privacy/`, CI job `Privacy scan`) stays green.
- Coverage thresholds from `CLAUDE.md` (line >= 85%, branch >= 75%) apply per new or modified
  production file in Python and TypeScript; no production file is excluded from measurement.
- File size: new modules stay under the 500-line guidance; review readers and serializers go in new
  modules rather than `payloads.py` or `dispatcher.py`.
- Mirror conflicts: the method list is mirrored in several files that other children also edit;
  one task updates every mirror, and the executor rebases on the integration branch.
- Frozen sidecar: `handlers_review.py` and `quicken_helper/splits/` use static imports only, so the
  PyInstaller build in `Desktop packaging smoke` resolves them.
- The memo limit (O2) is unverified; SB16 isolates it in one constant.

## Implementation Strategy

- Implementation scope: new package `quicken_helper/splits/` (allocator, builder, memo, flag
  codes, fingerprint, repository, migration registration); new `quicken_helper/sidecar/
  handlers_review.py` and `payloads_review.py`; modified `quicken_helper/sidecar/dispatcher.py`
  (one handler-table entry and docstring wording) and, per A1, `quicken_helper/sidecar/context.py`
  if the seam is not already provided by child 1; new schemas and examples under
  `contracts/sidecar-protocol/v1/`; modified `desktop/shared/protocol/v1-methods.ts`; new
  `desktop/renderer/review/` (`ReviewView.tsx`, `ReviewRow.tsx`, `CategoryEditor.tsx`,
  `TagEditor.tsx`, `reviewReducer.ts`, `reviewFormat.ts`); modified
  `desktop/renderer/merge/useSidecarTask.ts` (one union member) and `desktop/renderer/app.tsx`
  (one import, one element); `jest.config.cjs` gains a `reviewProductionFiles` list in the style of
  `mergeProductionFiles`.
- New functions and classes: `allocate_cents`, `build_splits` (pure), `build_memo`,
  `compute_input_fingerprint`, `FlagReason` (string enumeration), `SplitMode` (string enumeration),
  `SplitReviewRepository`, `REVIEW_HANDLERS`.
- Tests: mirrored under `tests/splits/`, `tests/sidecar/`, and `tests/desktop/renderer/review/`.
  Hypothesis properties use `@settings(derandomize=True, database=None, deadline=None)`. Repository
  tests use in-memory SQLite per test. Component tests use a `@jest-environment jsdom` docblock and
  a fake port. A review source-scan test modelled on `mergeSourceScan.test.ts` forbids `window`,
  `indexOf(`, `findIndex(`, Node or Electron imports, and `Number(` or `parseFloat` applied to
  amounts in `desktop/renderer/review/`. No temporary files, real waits, or network.
- Dependency changes: none. `hypothesis` and `jsonschema` are already development dependencies;
  storage dependencies are child 1's (E13).
- Logging: `logging.getLogger(__name__)` in the builder handler and repository; flag reasons logged
  at `info` with the transaction key only (no payee, description, or amount in log lines).
- Rollout: no feature flag; the view appears when the build has data. No export path exists in
  this epic.

## Acceptance Criteria

- [x] Hypothesis property tests (`derandomize=True`, `database=None`) show that for every generated synthetic reconciling transaction the split amounts sum exactly to the signed transaction amount, and that `build_splits` returns identical output for identical inputs and for any permutation of the item input order.
- [x] Unit and property tests of `allocate_cents` show an exact sum, each share within one cent of its exact quota, leftover cents assigned by largest remainder with the stated tie order, the equal-weight fallback when every weight is zero, and the sign of the total applied to every share (SB1, SB3).
- [x] Unit tests show item tax kept as listed, residual tax allocated over the taxable set with each step of the SB5 fallback chain, a small negative residual accepted and a larger one flagged `tax_inconsistent`, fees and discounts allocated like tax, and shipping allocated over every merchandise item by line total (SB4 to SB7).
- [x] Unit tests show a linked bottle deposit added to its item, an unlinked deposit allocated like a fee and flagged `deposit_unlinked`, absent fee kinds handled per SB10 with flag `fee_kinds_unknown`, and the tip assigned to the largest pre-tip group with ties resolved by the ordinal-smallest (category, tag) key, including the per-item tip rule (SB8 to SB10).
- [ ] Unit tests show that each no-split reason code of SB12 is produced by its triggering input with zero-cent tolerance, that such a transaction has no splits, and that approving it returns -32002 without creating splits.
- [x] Unit tests show the multi-charge rules: a charge with linked items built as an exact sub-order or flagged `multi_charge_unreconciled`, and a charge without item links allocated across the output units and flagged `charge_items_unknown`, with each charge's splits summing exactly to that charge (SB13).
- [x] Unit tests show a refund transaction split into the returned items' categories with positive amounts summing exactly to the refund amount (SB14).
- [x] Unit tests show `per_category_tag` mode producing one split per (category, tag) group ordered by the ordinal key with the group's item names in the memo, `per_item` mode producing one split per item in order-line sequence, and zero-amount splits dropped with `zero_amount` flagged when every split would be zero (SB15).
- [x] Unit and property tests show the SB16 memo rule: the joined names when they fit, the `+N more` form otherwise, the ellipsis form when no prefix fits, normalized whitespace, and a memo length never above `SPLIT_MEMO_MAX_LENGTH`, which is defined once in `quicken_helper/splits/` with a comment recording that the value is unverified.
- [ ] Unit tests show a split whose `category/tag` value exceeds 40 characters flagged `category_field_too_long` with the category and tag stored untruncated, and a tag containing `/`, `:`, or a control character rejected with -32602 (SB17, SB20).
- [x] Unit tests show tag precedence of manual override, then E8 result tag, then none; a split tag edit applied to every item of the group in `per_category_tag` mode and to the item in `per_item` mode; and no learned rule created by a tag edit (SB19).
- [ ] Repository tests on in-memory SQLite show the migration creating the SB26 tables, splits and item allocations reading back as `Decimal` equal to the written values, cascade replacement of a transaction's splits, item tag overrides persisting across rebuilds, and the `splits.mode` setting defaulting to `per_category_tag`.
- [ ] Repository and handler tests show every transition in the SB21 table, a rebuild with an unchanged input fingerprint writing nothing and keeping `approved`, approve-all-unflagged approving only `pending` rows and returning the count, list order of flagged then pending then approved with the SB24 tie order, and timestamps taken from the injected clock.
- [ ] Handler tests with fakes show `review.items.set_category` calling the record-correction API with the item description, merchant, and category, then rebuilding the transaction so that an approved row becomes `pending` or `flagged`.
- [ ] Each method in the API / CLI Surface table has a method schema, request and response examples (plus a finished example for `review.splits.build`), and passes the Python contract test and the TypeScript Ajv contract test, and the handshake `methods` list contains each of them.
- [ ] Contract tests show every pre-existing method schema and the existing `common.schema.json` `$defs/split` unchanged against the integration-branch base, and the handshake still reports `protocol_version` `1.0`.
- [ ] Python handler tests show -32602 for malformed params, -32002 for unknown keys or positions, -32007 while the build task runs, and a cancelled build leaving earlier transactions committed and consistent.
- [ ] jsdom component tests with a fake port show the review view listing one row per transaction with flagged rows first, expanding a row to its splits and items, approving one row, approving all unflagged rows, editing an item category through `review.items.set_category`, editing a split tag through `review.splits.set_tag`, disabling controls while the build task runs, and displaying a sidecar error.
- [ ] A review source-scan test shows no `window`, `indexOf(`, `findIndex(`, Node or Electron import, or numeric parsing of amounts in `desktop/renderer/review/`, and the existing Merge source-scan test still passes.
- [ ] Coverage reports show line coverage >= 85% and branch coverage >= 75% for every production file added or modified on the branch, in Python and TypeScript, with no production file excluded from measurement.
- [ ] Every fixture, example, and evidence file uses synthetic data only (for example payee `Example Store`), and the privacy scan passes.
- [ ] The Python and TypeScript toolchains of `CLAUDE.md` pass in one clean pass, including `npm run lint:arch`, and CI reports every required check green. (pending integration CI)

## Non-Goals

- Export of splits to Quicken or QIF emission of splits (held child 9).
- Changes to existing sidecar methods, existing schema definitions, or `protocol_version`.
- Learned tag rules, multiple tags per split, or a reconciliation tolerance setting.
- A router or navigation redesign of the desktop shell.
- Changes to the spreadsheet Merge flow beyond the one `TaskMethod` union member.

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests
- [ ] Behavior matches acceptance criteria on Windows CI (pending integration CI)
- [ ] Tests added (unit, property, repository, handler, contract, component)
- [ ] Edge cases and error handling covered by tests
- [ ] Upstream assumptions A1 to A5 reconciled and recorded in the plan
- [ ] Logging added without personal data
- [ ] Toolchain pass completed (format, lint, type check, architecture, test)

## Seeded Test Conditions (from potential)

- [ ] Unit and property-based tests for allocation, residual cents, and determinism
- [ ] Storage repository tests on in-memory SQLite
- [ ] Sidecar contract tests in Python and TypeScript
- [ ] Review view component tests in `jsdom`
