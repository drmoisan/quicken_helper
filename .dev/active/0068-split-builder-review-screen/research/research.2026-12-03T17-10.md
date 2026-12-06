# Research: split-builder-review-screen (Issue #68, epic #62 child 6)

- Mode: preparation research; no code changes.
- Inputs read: `.dev/epics/all-in-one-helper/epic.md` (E1 to E14, Owner Rules), `issue.md`, `spec.md`,
  `user-story.md` of this feature folder, `CLAUDE.md`, `AGENTS.md`, the `execution-environment` skill.
- Filename stamp: supplied by the orchestrator; this agent cannot read the host clock, so the stamp
  was not verified against UTC.
- Privacy: every example in this file is synthetic. No real names, payees, order numbers, amounts
  from real data, or host paths appear.

## 1. Current State Analysis (verified in this tree)

### 1.1 Sidecar method registration

- `quicken_helper/sidecar/dispatcher.py`, class `Dispatcher.__init__`: the method table is a dict
  literal of the four control methods plus `**SESSION_HANDLERS` and `**MATCH_HANDLERS`. Each handler
  module exports one `dict[str, Handler]` table (`handlers_match.py`, `MATCH_HANDLERS`). A new
  module `handlers_review.py` exporting `REVIEW_HANDLERS` and one added `**REVIEW_HANDLERS` line is
  the established extension point.
- Handshake `methods` list: `Dispatcher.method_names` returns `sorted(self._handlers)`, so it grows
  automatically when a handler table is merged in. `protocol_version` comes from
  `quicken_helper/sidecar/__init__.py` (`PROTOCOL_VERSION`) and stays `1.0`.
- Busy gate: `Dispatcher._call` rejects every non-control method with -32007 while
  `context.tasks.is_busy`. Review methods are therefore unavailable while the build task runs; the
  renderer must disable controls during a task (the Merge views already do, via `runAction`).
- Handler signature: `type Handler = Callable[[HandlerContext, JsonObject], JsonObject | DeferredStart]`
  in `context.py`. `HandlerContext` holds `state: SidecarState`, `services: SidecarServices`,
  `tasks: TaskManager`. `SidecarServices` is a frozen dataclass of injected callables with
  production defaults, which is how tests inject fakes without files (SD24). There is no storage or
  settings seam in `SidecarServices` today; child 1 (E2, E3) is expected to add one (assumption A1).
- Docstrings and comments that pin the current method count: `dispatcher.py` module docstring
  ("16 D3 names") and `Dispatcher` attribute docstring ("The 16 D3 methods").

### 1.2 Task progress and cancellation

- `quicken_helper/sidecar/tasks.py`: a long-running handler returns `context.tasks.begin(operation)`
  where `operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject`. The
  dispatcher writes `{"task_id"}` first, then starts the task (SD4). `NotificationProgressReporter`
  emits `task.progress` on `start(total, label=...)` and on each integer-percentage change of
  `advance()`. Cancellation is cooperative through `check_cancelled(token)` from
  `quicken_helper.utilities.progress` (used in `handlers_match.handle_categories_run`).
- Pattern for the build task (from `handle_transactions_run`): validate params and preconditions
  synchronously (so -32602/-32002 are immediate errors), then do the work inside `operation`,
  persisting only on success. For the split build, write per transaction inside the loop only after
  `check_cancelled`, so a cancelled run leaves earlier transactions committed and consistent (each
  transaction is its own unit; see section 6).

### 1.3 Contract layout and contract tests

- Layout: `contracts/sidecar-protocol/v1/` holds `common.schema.json`, `envelope.schema.json`,
  `errors.schema.json`, `methods/<method>.schema.json` (with `$defs` `params`, `result`, `request`,
  `response`, and for long-running methods `finished_result` and `finished`), `notifications/`, and
  `examples/<method>.request.json`, `.response.json`, and `.finished.json` for long-running methods.
- `common.schema.json` `$defs/decimal` is `^-?[0-9]+(\.[0-9]+)?$`: string-encoded decimals with no
  exponent and no thousands separator. `$defs/split` is `{category, memo, amount}` with
  `additionalProperties: false`, so a split carrying a `tag` needs a new `$defs/review_split`
  (do not change the existing `split` definition; E12 forbids changing existing methods).
- Python contract test `tests/sidecar/test_sidecar_contract.py`: validates every example against the
  schema selected by its file name (`example_schema_uri`), checks completeness against
  `D3_METHODS` (in `tests/sidecar/sidecar_harness.py`) and the `LONG_RUNNING` tuple, asserts
  `len(list(CONTRACT_ROOT.rglob("*.schema.json"))) == 21`, and drives every method through a
  dispatcher over fakes (`drive_all_methods`, `test_dispatcher_messages_validate` asserts
  `answered == set(D3_METHODS)`). `tests/sidecar/test_sidecar_dispatcher.py` asserts the handshake
  `methods` equals `D3_METHODS`.
- TypeScript contract test `tests/desktop/contracts/protocol-v1.contract.test.ts`: Ajv 2020 strict
  mode over every schema; `methodFixtures` is typed `{[M in MethodName]: ...}`, so the compiler
  requires one fixture per new method; asserts method-map keys equal the `methods/` file names and
  the renderer allowlist equals the method names minus `system.*`.
- `desktop/shared/protocol/v1-methods.ts`: hand-written `MethodMap`, `methodNameRecord` (compiler
  forces it to equal `MethodMap` keys), `METHOD_NAMES`. `desktop/shared/ipc/channels.ts` derives
  `RENDERER_METHOD_ALLOWLIST` from `METHOD_NAMES`, so new non-system methods become callable from
  the renderer without a channel change.
- Serialization: `quicken_helper/sidecar/payloads.py` serializes amounts with `str(Decimal)`. For
  computed values the builder must quantize to `Decimal("0.01")` and serialize with
  `format(value, "f")`, because `str()` of a Decimal can produce exponent notation (for example
  `0E-7`), which fails the `decimal` pattern.

### 1.4 Renderer

- No router: `desktop/renderer/app.tsx` renders `ConvertViewHost` and, inside `MergeApiProvider`,
  `MergeView`, stacked in one `<main>`. Child 3 (Orders view) and others will also add sections to
  `app.tsx` (E14), so the edit there should be one import and one element.
- Port pattern: `desktop/renderer/merge/mergeApi.ts` defines the `MergeApi` port, `callMethod`
  (typed by `MethodMap`, converts a rejected promise to -32603), `MergeApiProvider`, `useMergeApi`,
  `useMergeStatus`. `useSidecarTask.ts` runs one task at a time with notification buffering, and
  `createActionRunner` gives `runAction`, `callOrFail`, `runTask`, `cancel`. `TaskMethod` is a
  closed union of the five Merge task methods.
- Source scan `tests/desktop/renderer/merge/mergeSourceScan.test.ts` pins the Merge directory to
  exactly 11 files and forbids `window`, `indexOf(`, `findIndex(`, and Node/Electron imports. Review
  files must not be placed in `desktop/renderer/merge/`. The same value-identity convention (no
  index lookups) should apply to the review view: rows keyed by `transaction_key`, items by
  `item_key`.
- Component tests opt into jsdom with a `@jest-environment jsdom` docblock (`jest.config.cjs`
  comment; `testEnvironment: "node"` by default).
- `jest.config.cjs`: thresholds are read from `CLAUDE.md`; the glob key
  `"./desktop/**/*.{ts,tsx}"` already holds every new file under `desktop/` to both thresholds, and
  each feature also lists its files explicitly (`mergeProductionFiles`). The review feature should
  add a `reviewProductionFiles` list in the same style. Type-only files get no entry.

### 1.5 QIF split model in this repository

- `quicken_helper/data_model/q_wrapper/q_split.py`, `QSplit(category, amount, memo="", tag="")`;
  `emit_qif` writes `S<category>/<tag>` (or `S<category>` when the tag is empty), `E<memo>` only when
  the memo is non-empty, and `$<amount>`. `ISplit` (`interfaces/i_split.py`) carries `category`,
  `amount`, `memo`, `tag`.
- Parser: `qif_file_parser_emitter.py` splits a category with `value.split("/")` into exactly two
  parts; a value with two slashes raises `ValueError` at unpacking. A tag containing `/` would
  therefore break round-tripping in this repository's own parser.
- `qif_codes.py` documents `S` with "(40 characters maximum)" and leaves `%` commented out.

### 1.6 Python property testing

- `hypothesis = "^6.170.27"` and `jsonschema = "^4.26.0"` are in `[tool.poetry.group.dev.dependencies]`
  of `pyproject.toml`. Hypothesis is already used in `tests/controllers/test_pipeline_properties.py`
  and `tests/controllers/test_conversion_pipeline_properties.py` with the convention
  `@settings(derandomize=True, database=None, deadline=None)`, no fixtures, no patches. The split
  property tests should follow this convention (deterministic, no example database file, which also
  satisfies the no-temporary-files rule).

## 2. QIF Split Fields and Tag Encoding (external sources)

Verified sources:

- Wikipedia, "Quicken Interchange Format" (fetched): `S` split category, "Same format as L
  (Categorization) field. (40 characters maximum)"; `E` split memo, "any text to go with this split
  item"; `$` split amount, "Same format as T field"; `%` percent, "Optional—used if splits are done
  by percentage"; "The S, E, $, and % fields are repeated for each split of this transaction." The
  `L` field: subcategories after `:`, and "If the Quicken file uses Classes, this can be indicated by
  a slash (/) followed by the class literal."
- W3C mirror of the Intuit QIF document (`w3.org/2000/10/swap/pim/qif-doc/QIF-doc.htm`, fetched):
  `S` "Category in split (Category/Transfer/Class)", `E` "Memo in split", `$` "Dollar amount of
  split"; "Repeat the S, E, and $ lines as many times as needed". No `%` line, no tags, no limits.
- `respmech.com/mym2qifw/qif_new.htm` (fetched): same three split codes; no tags; no length limits.
- quiffen (`quiffen/core/split.py`, fetched): emits `S<category hierarchy>/<class>`, `E`, `$`, `%`.

Findings:

- None of the fetched sources mention Quicken tags. Current Quicken for Windows replaced classes
  with tags, and the class position after `/` in `L` and `S` is where this repository already writes
  the tag (`QSplit.emit_qif`). That mapping is consistent with the class syntax above but is not
  confirmed by an authoritative Quicken document I could retrieve (quicken.com and
  community.quicken.com returned HTTP 403).
- Multiple tags: the separator for more than one tag in one field could not be verified from any
  source. Recommendation: one tag per split; reject a tag containing `/` or `:` (and control
  characters) with -32602 so emitted values stay parseable by this repository's parser and avoid the
  subcategory separator.
- The 40-character limit applies to the whole `S` value. The builder should flag (not truncate) a
  split whose `category + "/" + tag` exceeds 40 characters, because truncating a category name would
  change its meaning.
- The `%` line is not needed: amounts are exact, and the held return route can emit `$` only.

## 3. Memo Length Limit

- No fetched source states a limit for `M` (transaction memo) or `E` (split memo). Quicken support
  and community pages were not retrievable (HTTP 403), and web search returned no relevant result.
  The limit is therefore unknown from verified evidence.
- Recommendation: a single module constant `SPLIT_MEMO_MAX_LENGTH = 64` in the splits package, used
  only by the truncation rule, with a comment that the value is unverified and is to be confirmed by
  the owner's QIF split-import test that gates held child 9. A lower value would hide item names
  without evidence that it is needed; the deterministic rule below guarantees the result never
  exceeds whatever constant is set, so a later correction is a one-line change and a rebuild.
- Truncation rule (deterministic):
  1. Item names in order-line sequence; each name normalized by replacing CR, LF, and tab with a
     space, collapsing runs of whitespace, and stripping ends (a newline would break the QIF line).
  2. `memo = "; ".join(names)`. If `len(memo) <= L`, use it.
  3. Otherwise choose the largest `k >= 1` such that `"; ".join(names[:k]) + f" +{n - k} more"` has
     length `<= L`, and use that.
  4. If no `k` fits, use `names[0][: L - len(suffix) - 3] + "..." + suffix` with
     `suffix = f" +{n - 1} more"` (suffix empty when `n == 1`). ASCII `...` avoids encoding issues.
  Properties to test: output length `<= L`; output is a pure function of the name list; equal to the
  join when it fits.

## 4. Allocation Design (recommended rules)

All arithmetic is done in integer cents (`int`) after converting each `Decimal` input with
`quantize(Decimal("0.01"))` and an exactness check (an input with sub-cent digits is flagged
`sub_cent_amount`, not rounded). Integer cents make the largest-remainder computation exact and
independent of the `decimal` context precision. Results are converted back to `Decimal` with
two places.

### 4.1 Core allocator

`allocate_cents(total: int, weights: Sequence[int], order_keys: Sequence[SortKey]) -> list[int]`
(Hamilton / largest-remainder):

- Allocate on `abs(total)` and reapply the sign at the end.
- `W = sum(weights)`; weights are non-negative. If `W == 0`, use equal weights of 1 (deterministic
  fallback; for example all items free but a fee present).
- `floor_i = (abs_total * w_i) // W`, `rem_i = (abs_total * w_i) % W`.
- Leftover `abs_total - sum(floor_i)` cents (always `< len(weights)`) go one each to the shares with
  the largest `rem_i`; ties broken by ascending `order_keys` (order-line sequence, then `item_key`).
- Guarantees: exact sum; each share within one cent of its exact quota; deterministic; a zero weight
  receives zero unless the fallback applies. Rationale: Hamilton is the standard method that meets
  the quota property, and the explicit tie order makes it reproducible.

### 4.2 Component rules (per order, then per charge)

Let merchandise items be the non-deposit item lines of the order (returned items included; see 4.6).

1. Item price: each item keeps its own line total (net of item-level discounts as the adapter
   reports them).
2. Item tax "as listed": an item with known item tax keeps it.
3. Residual tax `R = order_tax - sum(listed item tax)`: allocated over the taxable set with weights
   equal to item line totals. Taxable set: items with an explicit taxable flag if E6 provides one
   (assumption A4); otherwise items with listed tax `> 0`; if that set is empty, all merchandise
   items. A negative `R` is allowed only when `abs(R) <= number of taxable items` cents (per-item
   rounding); a larger negative residual flags `tax_inconsistent` and no splits are built.
4. Non-tax fees (E9: "allocated like tax"): each fee line allocated separately over the same
   taxable set and weights as residual tax. Order-level discounts (negative fee lines) use the same
   rule with sign.
5. Shipping: allocated over all merchandise items (taxable or not) by line total. Rationale: shipping
   cost is incurred by every shipped item regardless of tax status, and the owner's category
   definition has no shipping category, so landed cost per category is the most useful total.
   Tax on shipping is already inside `order_tax` and follows rule 3.
6. Bottle deposits: a deposit line linked to an item (assumption A4) is added to that item. An
   unlinked deposit is allocated like a fee and the transaction is flagged `deposit_unlinked`
   (splits are built; only the category is uncertain).
7. Tips: computed last. The whole tip goes to the category/tag group with the largest pre-tip
   amount (after rules 1 to 6); ties broken by the ordinal-smallest `(category, tag)` key. In
   per-item mode the tip is added to the item with the largest pre-tip amount inside that group
   (tie: lowest order-line sequence). Rationale: E9 fixes the target; the ordinal tie rule is total
   and independent of item order.

### 4.3 Grouping and output

- Default mode `category_tag`: one split per `(category, tag)` group; amount is the sum of its items'
  allocated cents; memo from section 3 over the group's item names; splits ordered by `(category,
  tag)` ordinal so output does not depend on item order. Per-item mode `per_item`: one split per
  item in order-line sequence, memo is the item name (truncated by the same rule).
- Splits with amount zero are dropped (their items remain visible in the item list). If every
  split would be zero, the transaction is flagged `zero_amount` and has no splits.

### 4.4 Reconciliation and flag-instead-of-force conditions

Tolerance is zero cents for every check, consistent with exact decimal arithmetic and with E10
receipts ("must reconcile ... exactly"). If any check fails the transaction is `flagged` with a
reason code and receives no splits:

- `order_unreconciled`: `subtotal != sum(item line totals)` or
  `total != subtotal + tax + shipping + sum(fees, tips, deposits)` (field names per assumption A4).
- `charge_mismatch`: single-charge order whose charge magnitude differs from the order total.
- `multi_charge_unreconciled`: multi-charge order whose charge amounts do not sum to the order total.
- `tax_inconsistent`, `sub_cent_amount`, `missing_category` (an item without a categorization result).

Per-shipment charges (E6: one order may match several charges):

- If the order model links each charge to its items (assumption A4, optional), build each charge as
  a sub-order: its items plus pro rata shares of the order-level tax, fees, and shipping (weights:
  the sub-order's share of the respective bases), and require the sub-order to equal the charge
  exactly; otherwise flag `multi_charge_unreconciled`.
- If items are not linked to charges, and the order itself reconciles, compute the order-level
  group amounts and allocate each charge's amount across the groups with `allocate_cents` (weights:
  group amounts). Each charge's splits sum exactly to that charge; the transaction is built and
  flagged `charge_items_unknown` so the owner reviews it. Rejected alternative: subset-sum matching
  of items to charges, which is exponential and can be ambiguous (a guess, which E6 forbids).

### 4.5 Sign convention

QIF bank purchases are negative (`T-12.50` in `tests/sidecar/sidecar_harness.py` `QIF_TEXT`). The
builder works in positive magnitudes and applies the sign of the Quicken transaction amount to every
split, so splits of a purchase are negative and of a refund positive, and
`sum(split amounts) == transaction amount` holds with the sign.

### 4.6 Refunds and returned items

- The original purchase keeps returned items in its splits: the charge included them.
- A refund transaction matched to a refund record (E6: refunds linked to the returned item) gets
  splits in the returned items' categories (E8: "a refund takes the category of the returned item").
  One returned item: one split with the full refund amount. Several: the refund amount allocated
  over the returned items by line total with `allocate_cents`. The refund amount is used as-is, so
  a restocking fee or partial refund still sums exactly.
- Net effect in Quicken: the purchase and the refund offset in the same category.

## 5. Split-Tag Source

- Default: no tag (empty string, matching `QSplit.tag`).
- Storage of a tag: an item-level override table (section 7). In default mode a split tag edit sets
  the tag on every item of that split's group; in per-item mode on that item. The builder then
  regroups, so tags survive every rebuild and the build stays a pure function of its inputs.
- Precedence: manual item tag override (this child) > tag from an E8 learned rule if the
  categorization result carries one (assumption A3, optional field) > none.
- A tag edit does not create a learned rule in this child. Rationale: tags typically mark a
  purpose or event specific to one purchase, so learning them from one edit would mis-tag later
  purchases of the same description; E8 defines corrections as category corrections. Whether E8
  should learn tags is an open question for child 5 (O3).

## 6. Review State Model

Per transaction, `review_state` in `{pending, flagged, approved}` plus a list of flag reasons
(build reasons from 4.4 and item flags from E8: low confidence, date-rule review).

| Event | From | To |
|---|---|---|
| build, inputs new or changed, no flags | any | pending |
| build, inputs new or changed, any flag | any | flagged |
| build, input fingerprint unchanged | s | s (no write) |
| approve one | pending | approved |
| approve one | flagged with splits | approved (reasons kept as history) |
| approve one | flagged without splits | rejected with -32002 |
| approve all unflagged | pending | approved (flagged rows untouched) |
| edit item category | any | rebuild, then pending or flagged |
| edit split tag | any | rebuild, then pending or flagged |

- Edit item category: call the E8 record-correction API (assumption A3), which makes the item's
  category a manual correction (highest E8 precedence) and clears that item's E8 flag; then rebuild
  the transaction synchronously (one transaction is small). An approved row returns to pending
  because its splits changed.
- Idempotency: the build stores `input_fingerprint`, the SHA-256 of a canonical JSON of the inputs
  (transaction amount, sign, order items and amounts, categories, tags, split mode, memo constant).
  A rebuild with an equal fingerprint writes nothing and keeps the state, so `approved` survives a
  re-run of the build task. Splits for one transaction are replaced in one database transaction.
- Approve-all-unflagged is a single storage update keyed on `review_state = 'pending'`; the
  response returns the count approved.
- List order (computed in Python): flagged, then pending, then approved; within a state by
  transaction date descending, then `transaction_key` ordinal.
- Timestamps (`built_at`, `approved_at`) come from an injected clock callable (determinism rule).

## 7. Storage (E2: SQLAlchemy 2.x Core, no ORM)

Tables registered as this child's own migration (assumption A2 names the registration API):

- `split_builds`: `transaction_key` TEXT PK; `retailer` TEXT; `order_id` TEXT; `transaction_amount`
  money; `split_mode` TEXT (`category_tag` | `per_item`); `input_fingerprint` TEXT; `review_state`
  TEXT with a CHECK on the three values; `flag_reasons` TEXT (JSON array of reason codes);
  `built_at` TEXT (ISO 8601 UTC); `approved_at` TEXT NULL.
- `split_lines`: `transaction_key` FK -> `split_builds` ON DELETE CASCADE; `position` INTEGER;
  `category` TEXT; `tag` TEXT NOT NULL DEFAULT ''; `memo` TEXT; `amount` money;
  PK (`transaction_key`, `position`).
- `split_line_items`: `transaction_key`, `position`, `item_key` TEXT, `allocated_amount` money;
  PK (`transaction_key`, `position`, `item_key`). Supports "expand to splits and items".
- `split_item_tags`: `retailer`, `order_id`, `item_key`, `tag` TEXT, `updated_at` TEXT;
  PK (`retailer`, `order_id`, `item_key`).
- Money columns use child 1's money type (NUMERIC on PostgreSQL, decimal text on SQLite, read back
  as `Decimal`; assumption A2). Unit tests run on in-memory SQLite.
- Repository class `SplitReviewRepository` in `quicken_helper/splits/` (E2: each child owns its
  repository), constructed over the child 1 engine/connection seam.
- Split mode setting: key `splits.mode` in the E3 settings file, default `category_tag` (assumption
  A2 for the typed accessor API).

## 8. Sidecar Methods (E12, additive)

Recommended names follow the existing `<area>.<noun>.<verb>` form:

| Method | Kind | Params | Result |
|---|---|---|---|
| `review.splits.build` | task | `{transaction_keys?: string[]}` (omitted: all matched) | finished: `{built, unchanged, flagged}` counts |
| `review.rows.list` | sync | `{}` | `{split_mode, rows: [row]}` row = key, date, payee, amount, state, flag_reasons, splits (category, tag, memo, amount, item_keys), items (item_key, description, category, amount, flags) |
| `review.rows.approve` | sync | `{transaction_key}` | `{row}` |
| `review.rows.approve_unflagged` | sync | `{}` | `{approved_count}` |
| `review.items.set_category` | sync | `{transaction_key, item_key, category}` | `{row}` |
| `review.splits.set_tag` | sync | `{transaction_key, position, tag}` | `{row}` |
| `review.settings.set_split_mode` | sync | `{split_mode}` | `{split_mode}` (the UI then runs the build) |

- Amounts are `$ref` `common.schema.json#/$defs/decimal`. New shared definitions (`review_split`,
  `review_item`, `review_row`) go in a new file or new `$defs` keys; existing definitions are
  unchanged.
- Payee in `review.rows.list` comes from the user's local database at run time; examples and
  fixtures use invented payees (for example `Example Store`).
- -32602 for an unknown key, invalid tag characters, or an unknown split mode; -32002 for approving
  a flagged row without splits or for an unknown `transaction_key`.

## 9. Renderer Design (E14)

- Files under `desktop/renderer/review/`: `ReviewView.tsx` (section with build button, task
  status, approve-all-unflagged, row list), `ReviewRow.tsx` (expandable row with splits and items),
  `CategoryEditor.tsx`, `TagEditor.tsx`, `reviewReducer.ts` (pure state: rows, expanded keys, error),
  `reviewFormat.ts` (pure display helpers). Amounts are displayed as received; the renderer does no
  arithmetic on money (no `Number`/`parseFloat` of amounts).
- Reuse: `callMethod`, `MergeApiProvider`/`useMergeApi`, `useSidecarTask`, and `createActionRunner`
  from `desktop/renderer/merge/`, by adding `"review.splits.build"` to the `TaskMethod` union in
  `useSidecarTask.ts` (one line) and rendering `ReviewView` inside the existing `MergeApiProvider` in
  `app.tsx`. Rejected alternative: a copy of the task hook under `review/` (about 170 duplicated
  lines, against the reuse rule). The Merge source scan pins file names, not content, so the
  one-line union change does not break it; `useSidecarTask.ts` becomes a modified file subject to
  the per-file coverage gate.
- Category choices for the editor: from the categories list that child 2 or 5 exposes (assumption
  A5); until then a free-text input validated server-side.
- Component tests in jsdom with a fake port, mirrored under `tests/desktop/renderer/review/`, plus a
  review source scan modelled on `mergeSourceScan.test.ts`.

## 10. Named Upstream Assumptions (to pin in the spec and reconcile at execution)

- A1 (child 1): `SidecarServices` or `HandlerContext` gains a seam to the storage engine and the
  settings store; tests inject in-memory SQLite and an in-memory settings fake.
- A2 (child 1): a migration registration API (for example `register_migration(...)` with ordered
  version identifiers), a money column type that maps to NUMERIC/decimal text and reads `Decimal`,
  and typed settings accessors. Exact names are unknown in this tree.
- A3 (child 5): a categorization result per item with `category`, `flags` (low confidence, review),
  `source` (manual, learned, date rule, LLM), and an optional `tag`; a record-correction function
  taking (item description, merchant, category) and returning the updated result; a read API for
  results by item key.
- A4 (child 3): `Order`, `OrderItem` (stable `item_key` or line sequence, description, quantity,
  unit price, line total, optional item tax, returned flag, optional taxable flag), typed fee lines
  (kind fee, tip, deposit, discount, with optional item link for deposits), `OrderCharge` (amount,
  optional date, optional item keys), refunds linked to returned items, and a persisted match record
  carrying a stable `transaction_key`, the Quicken transaction amount, date, and payee. E6 lists
  `fees` as one field; the split builder needs fee kinds to tell tips and deposits apart. If child 3
  does not provide kinds, tips and deposits cannot be distinguished and E9's tip and deposit rules
  cannot apply (open question O1).
- A5 (child 2 or 5): a list of valid category names for the editor and for validating
  `review.items.set_category`.

## 11. Rejected Alternatives (brief)

- Floating point or `Decimal` division for allocation: replaced by integer-cent Hamilton allocation
  for exactness and context independence.
- Last-split-absorbs-remainder rounding: deterministic but biased toward one split and can exceed a
  one-cent quota error; largest remainder is fairer and equally deterministic.
- Shipping as its own split or to the largest category: the former needs a category not in the
  definition; the latter distorts totals.
- Tolerance greater than zero for reconciliation: would force splits on inconsistent data, against
  the owner rule to flag instead.
- Subset-sum item assignment for multi-charge orders: exponential and ambiguous.

## 12. Testing Implications

- Pure allocator and builder (`quicken_helper/splits/`): unit tests per rule (tax listed plus
  residual, negative residual within and beyond tolerance, fees, shipping, deposits linked and
  unlinked, tip tie, refunds, zero weights, sign) and hypothesis properties with
  `derandomize=True, database=None, deadline=None`: sum equals transaction amount for every
  reconciling input; each allocation within one cent of quota; determinism (same input, same
  output) and invariance under permutation of item input order; memo length bound.
- Repository on in-memory SQLite: round-trip `Decimal`, state transitions, fingerprint
  idempotency, cascade replace, approve-all count.
- Sidecar: handler tests with fakes (pattern of `tests/sidecar/test_sidecar_handlers_match.py`),
  contract updates in both languages.
- Renderer: jsdom component tests for flagged-first order, expand, approve one and all unflagged,
  category edit call, tag edit call, disabled controls during the task, D4 error display.
- No temporary files, no waits, no network; fixtures fully synthetic.

## 13. Automation Feasibility

Nothing in this child requires human interaction or a third-party user interface. Split building is
a pure computation over stored data; storage uses in-memory SQLite in tests and the local database at
run time; the sidecar methods are JSON-RPC calls; the review view is the application's own React UI,
exercised in jsdom tests with a fake port. No retailer site, login, CAPTCHA, or Quicken UI is
touched (export to Quicken is held child 9). The owner's review actions are product features, not
steps needed to build, test, or verify this child.

## Numeric Derivation Evidence

The spec should not assert absolute totals of methods or schema files, because children 2, 3, 4, 5,
7, and 8 add methods concurrently. It should assert that the seven methods in section 8 are present
and that pre-existing methods are unchanged. The existing counts below are recorded because the
tests that pin them must be updated.

### Claim N1: existing v1 request methods = 16

- Complete Family: request methods of sidecar protocol v1 in this tree.
- Exhaustive Search Scope: `contracts/sidecar-protocol/v1/methods/` and
  `desktop/shared/protocol/v1-methods.ts`.
- Inclusion Rules: one `methods/*.schema.json` file per method; one `methodNameRecord` key per method.
- Exclusion Rules: notifications (`task.progress`, `task.finished`) and root schemas.
- Primary Search Strategy or Query Expression: Glob `contracts/sidecar-protocol/v1/**/*.schema.json`,
  filtered to the `methods/` folder.
- Primary Member Set: convert.run; match.categories.list, pair, run, unpair;
  match.transactions.list, pair, run, unpair; session.load_excel, load_qif, save; system.handshake,
  ping, shutdown; task.cancel.
- Primary Count: 16.
- Cross-check Search Strategy or Query Expression: Read of `methodNameRecord` in
  `desktop/shared/protocol/v1-methods.ts` (lines 213 to 230), plus Read of `D3_METHODS` in
  `tests/sidecar/sidecar_harness.py` (lines 310 to 327).
- Cross-check Member Set: the same 16 names in both listings.
- Cross-check Count: 16.
- Member-set Comparison: identical after normalizing `methods/<name>.schema.json` to `<name>`.

### Claim N2: existing schema files = 21

- Complete Family: every `*.schema.json` under `contracts/sidecar-protocol/v1/`.
- Exhaustive Search Scope: the whole `v1/` tree recursively.
- Inclusion Rules: file name ends in `.schema.json`.
- Exclusion Rules: `examples/*.json`.
- Primary Search Strategy or Query Expression: Glob `contracts/sidecar-protocol/v1/**/*.schema.json`.
- Primary Member Set: `common`, `envelope`, `errors` (3 root); the 16 method schemas of N1;
  `notifications/task.finished`, `notifications/task.progress` (2).
- Primary Count: 21.
- Cross-check Search Strategy or Query Expression: the full directory listing from Glob
  `contracts/sidecar-protocol/v1/**` partitioned by folder (root, `methods/`, `notifications/`,
  `examples/`).
- Cross-check Member Set: 3 root schemas + 16 method schemas + 2 notification schemas; examples
  excluded.
- Cross-check Count: 21, which also equals the assertion in `tests/sidecar/test_sidecar_contract.py`
  line 160.
- Member-set Comparison: identical.

With the seven methods of section 8 and no other child merged, the totals would become 23 methods
and 28 schema files (plus one more if the shared review definitions go in a new file); the executor
must recompute from the integration branch.

## Pre-Mortem

- Review checklists: a reviewer may flag hand-written duplication of the task hook, missing
  docstrings or loop intent comments, or money parsed in the renderer. Mitigation: reuse
  `useSidecarTask` with a one-line union extension, follow the docstring rules for every Python
  function, and keep money as strings in TypeScript with a source-scan test forbidding
  `parseFloat`/`Number(` on amount fields in `desktop/renderer/review/`.
- Coverage: new files `quicken_helper/splits/*`, `quicken_helper/sidecar/handlers_review.py`, and
  `desktop/renderer/review/*`, plus modified `dispatcher.py`, `context.py`, `useSidecarTask.ts`,
  `app.tsx`, `v1-methods.ts`, are each gated at 85% line and 75% branch. Mitigation: plan tests per
  file, add `reviewProductionFiles` to `jest.config.cjs`, and read per-file figures from the JSON
  reports, not the terminal totals.
- Mirror parity: the method list is mirrored in `v1-methods.ts` (`MethodMap`, `methodNameRecord`),
  `sidecar_harness.py` (`D3_METHODS`), `test_sidecar_contract.py` (`LONG_RUNNING`, the 21 count,
  `drive_all_methods`), the TS contract `methodFixtures`, and the dispatcher docstrings that say 16.
  Concurrent children edit the same lines, so integration merges will conflict. Mitigation: one task
  updates all mirrors together; the executor rebases on the integration branch and recomputes counts.
  This child changes no fact of the execution-environment brief, so no brief-update task is needed.
- File size: `payloads.py` is about 400 lines and `dispatcher.py` about 280. Mitigation: put review
  param readers and serializers in new modules (`quicken_helper/sidecar/payloads_review.py`,
  `handlers_review.py`) and split the builder into allocator, builder, memo, and repository modules
  well under 500 lines each.
- Test isolation: storage tests must use in-memory SQLite per test, settings via an in-memory fake,
  hypothesis with `database=None` (no `.hypothesis/` writes), a fake clock, and no module-level
  engine. Jest tests reset mocks in `afterEach` and use no real timers.
- CI-only behavior: Pyright runs on Linux pinned to the Windows platform; tests must not depend on
  `%APPDATA%` or the credential vault; PostgreSQL tests, if any, are integration-marked and excluded
  locally. The packaging smoke job freezes the sidecar with PyInstaller, so any new import must be
  resolvable when frozen (SQLAlchemy dialect modules are child 1's concern, but the review handler
  import path must not add dynamic imports). Line endings normalize to LF in CI.
- Evidence: every gate run writes `Timestamp`, `Command`, `EXIT_CODE`, and `Output Summary` under
  `.dev/active/0068-split-builder-review-screen/evidence/<kind>/` with clock-read UTC stamps, and
  the privacy scan result is recorded; no artifact records host paths or real data.

## Open Questions

- O1 (child 3): does the E6 model expose fee kinds (tip, deposit, discount), deposit-to-item links,
  a taxable flag, charge-to-item links, and a stable `transaction_key`? Without fee kinds the tip and
  deposit rules of E9 cannot be applied.
- O2: the Quicken for Windows memo limit (64 assumed, unverified) and the multi-tag separator; both
  to be confirmed by the owner's QIF import test that gates child 9.
- O3 (child 5): should a tag edit create a learned tag rule, and does the E8 result carry a `tag`?
- O4: whether E4 category names (for example with `": "`) equal the Quicken category path strings
  used in `S` lines; the 40-character check depends on the final string.
- O5: whether a zero-cent reconciliation tolerance flags too many retailer exports in practice; a
  setting can be added later without changing the allocation rules.
