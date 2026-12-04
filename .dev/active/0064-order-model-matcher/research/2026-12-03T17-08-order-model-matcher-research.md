# order-model-matcher — Research (Issue #64)

- Feature: order-model-matcher (child 3 of 8, epic #62 all-in-one-helper)
- Mode: preparation; research feeds `spec.md` and the atomic plan. No code is written in this run.
- Binding inputs: Owner Rules and decisions E1, E2, E3, E6, E12, E14 of `.dev/epics/all-in-one-helper/epic.md`.
- All paths are repository-relative. All examples are synthetic.
- Filename stamp: `2026-12-03T17-08` is not a clock reading. The researcher has no clock tool, so the stamp is a lower bound one minute after the newest feature-folder artifact (`plan.2026-12-03T12-07.md`, America/New_York, which is 17-07 UTC). The orchestrator may rename the file to a clock-read stamp.

## Summary of Findings

1. The QIF model already carries `Decimal` amounts and `datetime.date` dates. The public loading entry point is `quicken_helper.controllers.qif_loader.load_transactions_with_stats`. The parser keeps the sign as written in the file and encodes no purchase or refund convention.
2. The QIF parser yields transactions only for registers preceded by an `!Account` block. A bare `!Type:Bank` or `!Type:CCard` register without an account block yields zero transactions. The transaction source must treat zero transactions from a non-empty file as a reportable condition.
3. Sidecar methods are registered as name-to-handler dictionaries (`SESSION_HANDLERS`, `MATCH_HANDLERS`) that `Dispatcher.__init__` merges. The handshake `methods` list is derived from that table, so new methods appear in it automatically. Several existing tests pin the current counts (16 methods, 13 renderer methods, 21 schema files, 9 sidecar modules). Each of those tests must be updated in the same change.
4. The renderer has no navigation. `App` stacks `ConvertViewHost` and `MergeView` inside `<main>`. The renderer method allowlist is derived from `METHOD_NAMES`, so the main and preload layers need no change for new methods.
5. Child 1 modules (`quicken_helper/storage/`, `quicken_helper/settings/`, `quicken_helper/credentials/`) are absent from this tree. The plan must bind to child 1's names in a Phase 0 task on the integration branch.
6. The privacy scanner flags `.qif`/`.csv` files outside `tests/fixtures/synthetic/`, `.sqlite`/`.db` files anywhere, Luhn-valid 13–19 digit numbers that start with 2–6, ABA-valid 9-digit numbers, and e-mail addresses. Synthetic order identifiers should therefore be non-numeric, for example `SYN-ORDER-0001`.

## Current State Analysis

### QIF data model (question 1)

Representation:

- `quicken_helper/data_model/q_wrapper/q_transaction.py`, `QTransaction` (mutable `@dataclass`, `@total_ordering`):
  - `amount: Decimal`, default `Decimal(0)`.
  - `date: date`, default sentinel `date(1900, 1, 1)`. `is_valid()` is false for the sentinel.
  - `payee: str`, `memo: str`, `category: str`, `tag: str`, `action_chk: str` (check number).
  - `account: IAccount` (a `QAccount`), `type: IHeader` (header code such as `!Type:Bank` or `!Type:CCard`).
  - `cleared: EnumClearedStatus`.
  - `splits: list[ISplit]` (`splits_exist()`), `security: ISecurity` (sentinel `_MISSING_SECURITY`).
  - `QTransaction` has no stable identifier.
- `q_split.py`, `QSplit`: `category: str`, `amount: Decimal`, `memo: str`, `tag: str`.
- `q_account.py`, `QAccount`: `name`, `type` (text such as `Bank` or `CCard`), `description`, `limit: Decimal`, `balance_amount: Decimal`, `balance_date: date`. Equality and hashing use `name`, `type`, and `header` only.
- `q_file.py`, `QuickenFile`: `accounts`, `categories`, `tags`, `transactions: list[ITransaction]`.
- The structural protocol is `quicken_helper/data_model/interfaces/i_transaction.py`, `ITransaction` (runtime-checkable). It lists the same fields, with `amount: Decimal` and `date: date`.

Parsing path:

- `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py`, `QifFileParserEmitter.parse(text)`:
  1. `break_into_sections` splits the text into sections.
  2. `parse_transactions` extracts account groups with `_PATTERN` (`^(!Account[^\^]+\^\r?\n!Type:[^\r\n]+\r?\n)([^!]*)`).
  3. `_parse_transaction_entry` maps the line codes: `D` to date, `T`/`U` to amount, `P` to payee, `M` to memo, `L` to category, with `Category/Tag` split on `/`. `S`/`E`/`$` lines build splits, and `C` sets cleared.
  4. `quicken_helper.utilities.core_util.from_dict` builds the object. It converts text through `quicken_helper/utilities/converters_scalar.py`: `to_decimal` for amounts (it strips thousands separators and handles parentheses) and `to_date` for QIF dates, including the `M/D'YY` form.
- `transaction_parser_emitter.py` is empty; it is not the parsing path.
- Account-block requirement: transactions are extracted only through `_PATTERN`, which requires an `!Account ... ^` block immediately before the `!Type:` line. A file that holds only `!Type:Bank` followed by entries is classified as a `Transaction` section, but `_extract_transaction_groups` finds no group and returns no transactions. This was verified by reading the code and was not exercised by a test. Every parser test in `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py` builds its input with the `_header()` helper (`!Account / N<name> / T<type> / ^ / !Type:<type>`). The sidecar harness `QIF_TEXT` in `tests/sidecar/sidecar_harness.py` uses the same form.

Loading entry points (`quicken_helper/controllers/qif_loader.py`):

- `load_transactions_with_stats(path, encoding="utf-8", *, progress=NULL_PROGRESS, cancellation=None) -> tuple[list[ITransaction], ParseStats]` is the recommended public entry point for a transaction source. It reads through `open_for_read`, which tests patch at `quicken_helper.controllers.qif_loader.open_for_read`. It converts parse errors into `ParseStats.errors` and re-raises `OperationCancelledError`.
- `parse_qif_unified_protocol(path, encoding, *, progress, cancellation) -> IQuickenFile` returns the whole file.
- `quicken_helper/controllers/data_session.py`, `DataSession.load_qif(...)`, wraps `load_transactions_with_stats` and caches `qif_txns`, `qif_path`, and `qif_stats`. The sidecar reaches it through `SidecarServices.load_qif` (`default_load_qif` in `quicken_helper/sidecar/context.py`).

Sign convention:

- No production code maps purchases or refunds to a sign. The parser keeps the `T` value as written. The only `CCard` reference in production code is the section map entry `"!type:ccard": "Transaction"`.
- Tests represent a bank purchase as negative: `test_parse_bank_transaction_maps_fields` parses `T-12.34` and expects `Decimal("-12.34")`. The sidecar harness `bank_rows()` and `Session` fixtures use negative bank amounts such as `Decimal("-5")`.
- No test fixes the credit-card sign. `test_parse_multiple_account_blocks_assigns_each_transaction_its_account` uses positive `CCard` amounts without meaning.
- Recommended convention for the spec: in both `Bank` and `CCard` registers, a purchase (a charge) is a negative amount and a refund (a credit) is a positive amount. This matches Quicken's QIF export of credit-card registers, where a charge reduces the register balance. The convention for `CCard` is not verified in this repository. The spec should therefore keep it in one pure function, `charge_sign_amount(...)`, and record a confirmation item from the owner's QIF sample. See Open Decisions.
- Transfers: `quicken_helper/controllers/transfer_guard.py` provides `is_transfer_category` (a bracketed `[Account]` category) and `holds_transfer(txn)`. The matcher should exclude transfer transactions from its candidates.

### Sidecar (question 2)

Registration and dispatch:

- `quicken_helper/sidecar/dispatcher.py`, `Dispatcher.__init__`, builds `self._handlers` from:
  - the four control methods (`system.handshake`, `system.ping`, `system.shutdown`, `task.cancel`);
  - `**SESSION_HANDLERS` (`handlers_session.py`: `session.load_qif`, `session.load_excel`, `session.save`, `convert.run`);
  - `**MATCH_HANDLERS` (`handlers_match.py`: the eight `match.transactions.*` and `match.categories.*` methods).
- `_call` checks the method name first (-32601). It then applies the busy gate, which returns -32007 for any method outside `CONTROL_METHODS` while a task is registered, and finally calls `handler(context, params)`.
- A `Handler` (`context.py`) is `Callable[[HandlerContext, JsonObject], JsonObject | DeferredStart]`.
- Handshake: `_handshake` returns `{"protocol_version", "sidecar_version", "methods": self.method_names}`, where `method_names` is `sorted(self._handlers)`. Adding a module table to `__init__` extends the handshake with no other change. `PROTOCOL_VERSION` stays `1.0`.

Adding a handler module: create `handlers_orders.py` with an `ORDERS_HANDLERS: dict[str, Handler]` table, import it in `dispatcher.py`, and add `**ORDERS_HANDLERS` to `self._handlers`.

Long-running work:

- `quicken_helper/sidecar/tasks.py`, `TaskManager.begin(operation)`, returns a `DeferredStart` whose `result` is `{"task_id": "task-<n>"}`. The dispatcher writes that response and then calls `start()`.
- `TaskManager` submits the operation to `quicken_helper.controllers.task_runner.TaskRunner` with a `NotificationProgressReporter` (emits `task.progress`) and a `CancellationToken`.
- The done callback writes a single `task.finished`. `error_for_exception` maps `RpcError`, `OSError` (-32003), and `PipelineStepError`; any other exception becomes -32603.
- A `TaskOperation` is `Callable[[ProgressReporter, CancellationToken], JsonObject]`.
- `check_cancelled(token)` in `quicken_helper/utilities/progress.py` is the cooperative check point.
- The `TaskRunner` named by E12 is the controller-level runner. Handlers use it through `TaskManager`.

Payloads (`quicken_helper/sidecar/payloads.py`, 490 lines):

- `ParamReader` gives -32602 with `data={"param","reason"}` for an unknown key, a missing key, or a wrong type. One `read_*` function per method returns a frozen dataclass.
- Decimals are serialized as `str(amount)`, and dates as `serialize_date` (ISO text, or `null` for the sentinel).
- `contracts/sidecar-protocol/v1/common.schema.json` defines `decimal` as a string with pattern `^-?[0-9]+(\.[0-9]+)?$` and `date_or_null`.
- Risk: `str(Decimal)` can produce exponent text (for example `1E+1`), which fails that pattern. New serializers should format with `format(value, "f")`.
- `payloads.py` is already near the 500-line guidance tier, so the order readers and serializers belong in a new module.

Services and state:

- `SidecarServices` (frozen dataclass of injectable callables with production defaults) and `SidecarState` (`DataSession` plus the optional match sessions) are in `context.py`.
- There is no storage or settings handle yet. Child 3 needs an injectable orders service, for example a `SidecarServices.orders` factory field or an `OrdersService` protocol with an in-memory fake, so handler tests use fakes and no temporary files.

Contract layout (`contracts/sidecar-protocol/v1/`):

- Root: `common.schema.json`, `envelope.schema.json`, `errors.schema.json`.
- `methods/<method>.schema.json`: `$defs` `params`, `result`, `request`, `response`, plus `finished_result` and `finished` for a long-running method.
- `notifications/task.progress.schema.json` and `notifications/task.finished.schema.json`.
- `examples/<method>.request.json`, `.response.json`, and `.finished.json` (long-running only), plus `error.<code>.json` and the `task.*` examples.
- The `$id` base is `https://quicken-helper.invalid/contracts/sidecar-protocol/v1/`.

Python contract tests (`tests/sidecar/test_sidecar_contract.py`, with helpers in `tests/sidecar/sidecar_harness.py`):

- `test_every_example_validates` globs `examples/*.json` and selects the schema from the file name (`example_schema_uri`).
- `test_contract_completeness` iterates `D3_METHODS` (a hard-coded list in `sidecar_harness.py`) and the hard-coded `LONG_RUNNING` tuple. It requires the expected example set exactly (no missing and no unexpected files) and asserts `len(rglob("*.schema.json")) == 21`.
- `test_dispatcher_messages_validate` drives every method through `drive_all_methods` and asserts `answered == set(D3_METHODS)`.
- `tests/sidecar/test_sidecar_dispatcher.py`, `test_handshake_lists_sorted_d3_methods`, asserts `methods == D3_METHODS`.
- `tests/sidecar/test_sidecar_main.py`, `test_sidecar_modules_import_no_network_or_schema_module`, asserts that `quicken_helper/sidecar/*.py` holds exactly 9 files, and denies imports of `socket`, `http`, `asyncio`, `urllib`, `ssl`, and `jsonschema`.

TypeScript contract tests:

- `tests/desktop/contracts/protocol-v1.contract.test.ts` compiles every schema with Ajv 2020 in strict mode and validates every example.
- It validates one typed fixture per method in `methodFixtures`. The fixture type is a mapped type over `MethodName`, so the compiler requires a fixture for each new method.
- It checks that `METHOD_NAMES` equals the `methods/` file stems.
- It checks that the renderer allowlist has length `METHOD_NAMES.length - 3`.

Further count pins:

- `tests/desktop/shared/protocol/v1-methods.test.ts` ("METHOD_NAMES lists the sixteen v1 methods", `expectedCount = 16`).
- `tests/desktop/shared/ipc/channels.test.ts` (`expect(methods).toHaveLength(13)`).

### Renderer (question 3)

Layers:

- `desktop/shared/protocol/v1-methods.ts`: the hand-written `MethodMap` and the `methodNameRecord` (a compile-checked `Record<MethodName, true>`) from which `METHOD_NAMES` is derived.
- `desktop/shared/ipc/channels.ts`: `RENDERER_METHOD_ALLOWLIST = METHOD_NAMES.filter(non-system)` and `isAllowedMethod`.
- `desktop/main/ipc-handlers.ts`: guards invoke calls with `isAllowedMethod`.
- `desktop/preload/create-bridge.ts`: exposes `window.quickenHelper`.
- A new method therefore needs only a `MethodMap` entry and a `methodNameRecord` entry. Main and preload are unchanged.

Views:

- `desktop/renderer/app.tsx`, `App`, renders `<main>`, an `<h1>`, `SidecarStatusBanner`, `ConvertViewHost`, and `MergeView` inside `MergeApiProvider`. There is no router or tab navigation at the application level.
- `MergeView` uses a local two-tab control (`role="tablist"`).
- `desktop/renderer/merge/mergeApi.ts` defines the port `MergeApi` (`invoke`, `onNotification`, `openFile`, `saveFile`, `status`), `createMergeApi(bridge, status)`, the typed `callMethod<M>`, `MergeApiProvider`, and `useMergeApi`.
- `desktop/renderer/merge/useSidecarTask.ts` defines `useSidecarTask` (one task at a time, with buffering of notifications that arrive before the `task_id` response) and `createActionRunner`. `TaskMethod` is a closed union of five long-running method names.
- `desktop/renderer/merge/IndexedRowTable.tsx` is an accessible single-selection table keyed by a protocol `index`.

Layer rules (`.dependency-cruiser.cjs`):

- `renderer-only-renderer-and-shared`, `renderer-no-node-builtins`, `preload-allowed-imports`, `main-not-renderer`, `shared-no-other-layers`, `shared-no-node-or-electron`, `electron-value-import-outside-entry`, `no-circular`, and `not-to-unresolvable`.
- `desktop/renderer/orders/` may import `desktop/renderer/merge/` (both are renderer) and `desktop/shared/`.

Jest (`jest.config.cjs`):

- Thresholds are read from `CLAUDE.md`.
- The glob key `./desktop/**/*.{ts,tsx}` applies both thresholds to every production file. Explicit per-file lists (`shellProductionFiles`, `convertViewProductionFiles`, `mergeProductionFiles`) name the files by feature. By that convention child 3 adds an `ordersProductionFiles` list.
- `collectCoverageFrom` covers all of `desktop/`.
- Renderer tests opt into jsdom with a `@jest-environment jsdom` docblock.

Renderer tests (`tests/desktop/renderer/`):

- They use `@testing-library/react`, `FakeQuickenHelperApi` (`tests/desktop/support/fake-quicken-helper-api.ts`), and `flushPromises` (`tests/desktop/support/fake-scheduler.ts`), follow Arrange–Act–Assert, and call `jest.resetAllMocks()` in `afterEach`.
- `tests/desktop/renderer/app.test.tsx` asserts `api.statusListeners.size === 2`. An Orders view must reuse the root's status store and not subscribe to status again.
- `tests/desktop/renderer/merge/mergeSourceScan.test.ts` asserts that the Merge folder holds exactly 11 `.ts`/`.tsx` files. Editing `useSidecarTask.ts` to widen `TaskMethod` does not change that count. A new file under `merge/` would.

### Storage contract from E2 and E3 (question 4)

Verified absence: a glob of `quicken_helper/{storage,settings,credentials,orders,categories}/**` returns no files, and a glob of `.dev/**/*storage*` returns no files. `pyproject.toml` lists no `sqlalchemy`, `psycopg`, or `keyring`.

What child 3 consumes from child 1 (from E2 and E3 only):

| Item | Source | Use in child 3 |
|---|---|---|
| Storage interface over two engines (PostgreSQL 16, SQLite fallback) | E2 | Repository receives an engine or connection provider; never selects an engine itself. |
| SQLAlchemy 2.x Core, no ORM | E2 | `Table` definitions and Core statements in `quicken_helper/orders/repository.py`. |
| Ordered, versioned migrations registry | E2 | Child 3 registers its tables as new migrations. |
| Per-package repository class | E2 | `OrderRepository` and `MatchRepository` in `quicken_helper/orders/`. |
| Money columns: `NUMERIC` on Postgres, decimal text on SQLite, read back as `Decimal` | E2 | Every amount column uses child 1's money type. |
| In-memory SQLite in unit tests; Postgres tests marked `integration`, CI only | E2 | Repository tests use child 1's in-memory engine factory. |
| Settings JSON in the per-user data directory with typed accessors | E3 | Sync start date accessor, default 2025-01-01. |
| `CredentialStore` | E3 | Not used by child 3. |

Binding recommendation:

- Add a Phase 0 task that runs after child 1 has merged into `epic/all-in-one-helper-integration`. The task reads the merged `quicken_helper/storage/` and `quicken_helper/settings/` modules and records the exact symbols in `evidence/baseline/`:
  - the engine factory and in-memory test factory;
  - the migration registration API and the version ordering rule;
  - the money column type;
  - the transaction/connection helper;
  - the settings accessor name and the default for the sync start date;
  - any sidecar context or service additions child 1 makes.
- The task also re-counts the pinned totals listed in `## Numeric Derivation Evidence`, because child 1 may add sidecar methods or modules.
- Isolate every child 1 dependency behind child 3's own seams: the repository constructor takes child 1's connection provider, and the matcher takes `sync_start: date` as a plain argument. Only the repository, the migration module, and the sidecar wiring import child 1. A name change in child 1 then affects at most three files.
- If the settings accessor for the sync start date is not in child 1's merged surface, child 3 adds the key through child 1's registration mechanism, and the spec records this as a refinement under E3.

### Test conventions (question 5)

- Layout: `tests/` mirrors the package, for example `tests/controllers/`, `tests/sidecar/`, `tests/data_model/...`. `pyproject.toml` sets `testpaths = ["tests"]`, `pythonpath = ["."]`, and the markers `integration` and `golden`, which are excluded from local gates. `addopts` writes `artifacts/python/lcov.info` and `artifacts/python/coverage.json`.
- Hypothesis (`hypothesis = "^6.170.27"`, dev group) is used in `tests/controllers/test_pipeline_properties.py` and `tests/controllers/test_conversion_pipeline_properties.py`. The established settings are `derandomize=True`, `database=None`, and `deadline=None`, with no fixtures or patches inside `@given` tests.
- No temporary files:
  - QIF text is fed in memory, either by calling `QifFileParserEmitter().parse(text)` directly (parser tests) or by patching `quicken_helper.controllers.qif_loader.open_for_read` to return `io.StringIO(text)` (`tests/controllers/test_qif_loader_protocol.py`).
  - The sidecar tests inject `SidecarServices` fakes and run tasks inline (`InlineExecutor`) or queued (`QueuedExecutor` in `sidecar_harness.py`).
- Coverage thresholds (`CLAUDE.md` `## Coverage Thresholds`): line coverage at least 85% and branch coverage at least 75%, per new or modified production file in Python and TypeScript.
- `jsonschema` is a dev dependency used only in tests.

### Privacy constraints (question 6)

Rules (`scripts/privacy/rules.py` and `scripts/privacy/scan.py`; CI job `Privacy scan` runs `python -m scripts.privacy.check_private_data` in `range` and `tree` modes):

| Rule | What it flags |
|---|---|
| PRV001 | User-profile paths (`<drive>:\Users\<name>`, `/Users/<name>`, `/home/<name>`) unless the name is a placeholder such as `user` or `example`. |
| PRV002 | E-mail addresses outside `example.com/.org/.net`, `.invalid`, `.test`, `.example`, and the noreply addresses. |
| PRV003 | Luhn-valid 13–19 digit numbers that start with 2–6, with optional space or dash separators. |
| PRV004 | 9-digit numbers with an assigned routing prefix and a valid ABA checksum. |
| PRV005 | Assignable `ddd-dd-dddd` forms. |
| PRV006 | Session links. |
| PRV007 | Secret forms, including `sk-ant-` keys. |
| PRV008 | Generated files: `.sqlite`, `.db`, `.log`, `.env`, coverage data. |
| PRV009 | `.qif .qfx .ofx .qdx .qbo .csv .xls .xlsx .xlsm` files outside `tests/fixtures/synthetic/`. |
| PRV010 | `- Author:` lines under `.dev/` whose value is not `repository owner`. |
| PRV011 | Owner patterns supplied from a repository secret, except public tokens. |
| PRV012 | Commit identities that are not noreply addresses. |

Consequences for fixtures and docs:

- Keep QIF text inline in tests, which also satisfies the no-temporary-file rule. Never commit a `.qif`, `.csv`, `.db`, or `.sqlite` file.
- Use non-numeric synthetic order identifiers (`SYN-ORDER-0001`) and short amounts (`12.50`). A realistic retailer-style digit-group identifier can match PRV003 by chance.
- Use generic payees (`Synthetic Store`) and accounts (`Checking`, `Card`).
- Contract examples under `contracts/` are scanned as text. The same rules apply.

## Candidate Approaches

### Matching assignment

- **A. Component-isolated unique matching (selected).**
  1. Build the bipartite candidate graph between targets (order charges and refunds) and transactions. An edge requires an exact sign-adjusted amount, a date in the window, a transaction that is not already used, and a transaction that is not a transfer.
  2. Auto-pair only a connected component of exactly one target and one transaction.
  3. Treat one further case as unambiguous at the order level: a component whose targets all belong to one order and have one equal amount, with exactly as many transactions as targets. Its pairing is assigned deterministically by transaction date, then transaction key, and target position.
  4. Flag every other component with edges as `ambiguous`, with its candidate keys, and every target without edges as `no_candidate`.

  Advantages: it never guesses across orders, it is deterministic and independent of input order (a property-test target), and it is pure. It reads as "flagged, never guessed" in E6.

- Rejected alternatives:
  - **B. Iterative elimination (constraint propagation).** It assumes that every target has its transaction in the QIF. A missing transaction then silently mis-pairs another order, which is a guess.
  - **C. Greedy by date proximity.** The result depends on order, and it guesses between equal candidates.

### Persistence of match results

- **Selected: persist the final state per run.** `order_matches` holds the paired rows, with `status` `auto` or `manual`. `order_match_reviews` holds the flagged targets. A run replaces all `auto` rows and all reviews in one transaction and keeps `manual` rows, whose targets and transactions are removed from the matcher input.
- Rejected: an append-only match-event log. It adds query complexity without a stated requirement.

### Transaction identity

QIF has no identifier, so persisted matches need a derived key.

- **Selected:** `transaction_key` is the lowercase hex SHA-256 of a normalized tuple: account name, account type, ISO date, amount in `format(amount, "f")`, payee, check number, and an occurrence ordinal among identical tuples within one load.
- The key is stored only in the local database, never in the repository.
- Rejected: a positional index, as the existing Merge methods use. It is unstable across QIF exports.

## Behavior Semantics

Model invariants, checked at construction with zero tolerance:

- Every amount is `Decimal`. A `float` is rejected with `TypeError`. A non-finite value is rejected.
- An optional amount is `Decimal | None`, and `None` means the source omitted the value. The order exposes `unverified_checks: tuple[str, ...]`, which names each invariant that could not be evaluated because an operand was `None`. That tuple is the explicit omitted-value flag.
- Raise `OrderInvariantError(ValueError)` with `check` and `detail` for each violation.

| Check | Rule |
|---|---|
| `item_line_total` | `quantity * unit_price == line_total` when both are known |
| `items_subtotal` | `sum(item.line_total) == subtotal` |
| `order_total` | `subtotal + tax + shipping + fees - discounts == total` (see the discount decision) |
| `charges_total` | `sum(charge.amount) == total` when `charges_complete` is true; otherwise listed as unverified |
| `refund_item` | a refund references an existing item position; that item has `returned` true; refunds per item are at most `line_total + item_tax` (`item_tax` counts as 0 when omitted, and the check is then listed as unverified) |
| `positivity` | `quantity > 0`; `line_total >= 0`; charge and refund amounts `> 0` (sign is applied only at matching) |
| `identity` | `retailer` and `order_id` are non-empty |

Matching rules:

- Exclusion: an order whose `order_date < sync_start` contributes no targets. `sync_start` defaults to 2025-01-01 through the child 1 settings accessor. Transactions with the sentinel date and transfer transactions are not candidates.
- Charge target: each `OrderCharge`. When an order has no charges, the order `total` is one implied charge, flagged `implied_charge`.
  - Expected transaction amount: `-charge.amount` (purchase convention).
  - Window: `order_date <= txn.date <= order_date + 5 days`, inclusive (E6).
- Refund target: each refund.
  - Expected amount: `+refund.amount`.
  - Window: `refund_date <= txn.date <= refund_date + 5 days`.
  - When `refund_date` is omitted, the target gets the review reason `refund_date_unknown` and is not auto-matched (see Open Decisions).
- One order may match several charge targets. Each transaction is used at most once across all orders and runs (unique constraint on `transaction_key`).
- Manual match pins a pair (`status='manual'`). It is rejected with -32602 when the amount or sign does not match, or when the transaction is already used. Whether the date window applies to manual matches is an open decision.
- Manual unmatch deletes the pair and records the pair in `order_match_rejections`, so a later run does not auto-pair it again.
- Determinism: the output is a pure function of (orders, transactions, pinned pairs, rejections, `sync_start`, window). Sorting is by stable keys only.

## Requirements Mapping and Proposed Design

### Module inventory (approximately 19 Python and 6 TypeScript production files)

| File | Responsibility |
|---|---|
| `quicken_helper/orders/__init__.py` | Package exports |
| `quicken_helper/orders/model.py` | `Order`, `OrderItem`, `OrderCharge`, `OrderRefund` (frozen dataclasses), `OrderInvariantError` |
| `quicken_helper/orders/invariants.py` | Pure invariant checks returning violations and the unverified list |
| `quicken_helper/orders/adapter.py` | `OrderSourceAdapter` protocol: `retailer: str`; `read(*, progress, cancellation) -> list[Order]`; input supplied at construction |
| `quicken_helper/orders/transactions.py` | `SourceTransaction` (frozen: `key`, `account`, `account_type`, `date`, `amount`, `payee`, `is_transfer`), `TransactionSource` protocol, `transaction_key()` |
| `quicken_helper/orders/qif_source.py` | `QifTransactionSource`: from a path through `load_transactions_with_stats`, or from a `Sequence[ITransaction]`; returns transactions and `ParseStats`; reports a non-empty file with zero transactions as a stats error |
| `quicken_helper/orders/schema.py` | SQLAlchemy Core `Table` definitions |
| `quicken_helper/orders/migrations.py` | Migration registration with child 1's registry |
| `quicken_helper/orders/repository.py` | `OrderRepository`: `upsert(order) -> UpsertOutcome` (`inserted`, `updated`, `unchanged`), `list_orders`, `get_order` |
| `quicken_helper/orders/match_repository.py` | `MatchRepository`: replace automatic results, pin and unpin manual pairs, list matches and reviews |
| `quicken_helper/orders/import_service.py` | `OrderImportService(repository)`: `import_from(adapter, *, progress, cancellation) -> ImportSummary` |
| `quicken_helper/orders/matching/__init__.py` | Package exports |
| `quicken_helper/orders/matching/targets.py` | Pure: orders to `MatchTarget` (charge, refund, implied), sign and window |
| `quicken_helper/orders/matching/candidates.py` | Pure: candidate graph |
| `quicken_helper/orders/matching/assign.py` | Pure: component analysis to `MatchResult` (pairs, reviews) |
| `quicken_helper/orders/matching/service.py` | `OrderMatchService`: loads from repositories and source, runs the pure matcher, persists |
| `quicken_helper/sidecar/handlers_orders.py` | `ORDERS_HANDLERS` |
| `quicken_helper/sidecar/payloads_orders.py` | Readers and serializers for order payloads |
| `quicken_helper/sidecar/context.py` (modified) | Injectable orders service field |
| `quicken_helper/sidecar/dispatcher.py` (modified) | Merge `ORDERS_HANDLERS` |
| `desktop/shared/protocol/v1-methods.ts` (modified) | `MethodMap` and `methodNameRecord` entries, order payload types |
| `desktop/renderer/orders/OrdersView.tsx` | Orders section: order table with match status, detail, run, pair and unpair actions |
| `desktop/renderer/orders/ordersReducer.ts` | Pure view state |
| `desktop/renderer/orders/ordersFormat.ts` | Row and status text |
| `desktop/renderer/orders/sources.ts` | Source registry |
| `desktop/renderer/app.tsx` (modified) | Render `OrdersView` inside the existing `MergeApiProvider` |
| `desktop/renderer/merge/useSidecarTask.ts` (modified) | Add `"orders.match.run"` to `TaskMethod` |

Adding `handlers_orders.py` and `payloads_orders.py` changes the sidecar module count from 9 to 11.

### Persistence tables (SQLAlchemy Core, registered as child 3 migrations)

| Table | Columns | Constraints |
|---|---|---|
| `orders` | `id` PK; `retailer` text; `order_id` text; `order_date` date; `subtotal`, `tax`, `shipping`, `fees`, `discounts`, `total` money nullable; `charges_complete` bool; `unverified_checks` text; `content_hash` text; `imported_at` timestamp from an injected clock | unique (`retailer`, `order_id`) |
| `order_items` | `order_pk` FK; `position` int; `description`; `quantity` money; `unit_price`, `line_total`, `item_tax` money nullable; `returned` bool | unique (`order_pk`, `position`) |
| `order_charges` | `order_pk`; `position`; `amount` money; `charge_date` date nullable | unique (`order_pk`, `position`) |
| `order_refunds` | `order_pk`; `position`; `item_position` int; `amount` money; `refund_date` date nullable | unique (`order_pk`, `position`) |
| `order_matches` | `order_pk`; `target_kind` (`charge`, `refund`, `implied`); `target_position`; `transaction_key`; `account`; `txn_date`; `txn_amount` money; `status` (`auto`, `manual`) | unique (`transaction_key`); unique (`order_pk`, `target_kind`, `target_position`) |
| `order_match_reviews` | `order_pk`; `target_kind`; `target_position`; `reason` (`ambiguous`, `no_candidate`, `refund_date_unknown`); `candidate_keys` text | replaced on each run |
| `order_match_rejections` | `order_pk`; `target_kind`; `target_position`; `transaction_key` | unique (all four) |

Upsert semantics:

- An unchanged `content_hash` is a no-op (`unchanged`).
- A changed hash replaces the child rows inside one transaction. `auto` matches and reviews of that order are deleted. `manual` matches whose target still exists are kept, and the others are deleted.
- Re-importing the same adapter output therefore yields only `unchanged` outcomes. This is the idempotence property.

### Sidecar methods (additive, E12)

These follow the `<area>.<noun>.<verb>` naming of `match.transactions.*`.

| Method | Kind | Params | Result |
|---|---|---|---|
| `orders.list` | sync | `{ "match_status"?: "matched"\|"partial"\|"review"\|"unmatched" }` | `{ "orders": [order_summary] }`; `order_summary` = `{ order_key, retailer, order_id, order_date, total (decimal or null), item_count, match_status, unverified_checks }` |
| `orders.get` | sync | `{ "order_key" }` | `{ "order": order_detail }`: items, charges, refunds, and matches, with amounts as `decimal` strings and dates as `date_or_null` |
| `orders.match.run` | task | `{}`; requires a QIF loaded through `session.load_qif` (-32002 `qif_loaded`) | `task_ref`; `finished_result` = `{ matched_count, review_count, unmatched_count, excluded_before_start_count }` |
| `orders.match.list` | sync | `{}` | `{ "matches": [match_row], "reviews": [review_row] }` |
| `orders.match.pair` | sync | `{ order_key, target_kind, target_position, transaction_key }` | `{ "matches": [...] }` |
| `orders.match.unpair` | sync | `{ order_key, target_kind, target_position }` | `{ "matches": [...] }` |

- `order_key` is the text `<retailer>:<order_id>`, or the `retailer` and `order_id` pair. The spec picks one. Text keeps the schema flat.
- Using the already-loaded QIF reuses the `session.load_qif` task and `DataSession` instead of adding a second file-loading method. `QifTransactionSource` wraps `state.data.qif_txns`.
- Shared definitions (`order_summary`, `order_detail`, `match_row`, `review_row`) go into `common.schema.json` as additive `$defs`.

### Renderer shape

`OrdersView` (`<section aria-label="Orders">`):

- an order table (an `IndexedRowTable`-like table keyed by order position in the latest list), with a match status column;
- a detail pane from `orders.get`;
- a "Run matching" button that runs `orders.match.run` through `createActionRunner` and `useSidecarTask`;
- pair and unpair actions for review rows;
- a "Sources" region that renders `ORDER_SOURCES`.

`OrdersView` is rendered inside the existing `MergeApiProvider` in `App`, so it reuses the port and the status store and adds no status listener.

Registry `desktop/renderer/orders/sources.ts`:

```ts
export interface OrderSourcePanelProps { readonly onImported: () => void; }
export interface OrderSourceEntry {
  readonly id: string;            // unique, kebab-case, e.g. "amazon-export"
  readonly label: string;
  readonly Panel: (props: OrderSourcePanelProps) => JSX.Element;
}
export const ORDER_SOURCES: readonly OrderSourceEntry[] = [];
export function validateOrderSources(entries: readonly OrderSourceEntry[]): readonly OrderSourceEntry[]; // throws on duplicate or empty id
```

- Children 4 and 7 each add one array entry and their own panel files.
- Registration tests:
  - the shipped registry is empty;
  - `validateOrderSources` rejects a duplicate id and an empty id;
  - `OrdersView` renders one panel per entry from an injected list, using a test-only list prop that defaults to `ORDER_SOURCES`.

## Numeric Derivation Evidence

### Claim N1: the v1 protocol currently has 16 methods; child 3 adds 6, for 22

- Complete Family: request methods served by `Dispatcher` and described under `contracts/sidecar-protocol/v1/methods/`.
- Exhaustive Search Scope: `quicken_helper/sidecar/dispatcher.py` (`self._handlers`), `quicken_helper/sidecar/handlers_session.py` (`SESSION_HANDLERS`), `quicken_helper/sidecar/handlers_match.py` (`MATCH_HANDLERS`), and `contracts/sidecar-protocol/v1/methods/*.schema.json`.
- Inclusion Rules: every key of the dispatcher handler table.
- Exclusion Rules: notifications (`task.progress`, `task.finished`).
- Primary Search Strategy or Query Expression: read the dispatcher table literal and the two module tables.
- Primary Member Set: `system.handshake`, `system.ping`, `system.shutdown`, `task.cancel`, `session.load_qif`, `session.load_excel`, `session.save`, `convert.run`, `match.transactions.run`, `match.transactions.list`, `match.transactions.pair`, `match.transactions.unpair`, `match.categories.run`, `match.categories.list`, `match.categories.pair`, `match.categories.unpair`.
- Primary Count: 16 (4 + 4 + 8).
- Cross-check Search Strategy or Query Expression: glob `contracts/sidecar-protocol/v1/methods/*` file names.
- Cross-check Member Set: `convert.run`, `match.categories.list`, `match.categories.pair`, `match.categories.run`, `match.categories.unpair`, `match.transactions.list`, `match.transactions.pair`, `match.transactions.run`, `match.transactions.unpair`, `session.load_excel`, `session.load_qif`, `session.save`, `system.handshake`, `system.ping`, `system.shutdown`, `task.cancel`.
- Cross-check Count: 16.
- Member-set Comparison: the normalized sorted sets are identical. They also equal `D3_METHODS` in `tests/sidecar/sidecar_harness.py`. With the 6 proposed methods (`orders.list`, `orders.get`, `orders.match.run`, `orders.match.list`, `orders.match.pair`, `orders.match.unpair`) the total is 22, provided child 1 adds no method. That condition is re-verified in Phase 0.

### Claim N2: schema files are currently 21, and become 27 with child 3

- Complete Family: `*.schema.json` files under `contracts/sidecar-protocol/v1/` (the `rglob` of `test_contract_completeness`).
- Exhaustive Search Scope: the contract root, `methods/`, and `notifications/`.
- Inclusion Rules: file name ends in `.schema.json`.
- Exclusion Rules: `examples/`, which holds no schema files.
- Primary Search Strategy or Query Expression: glob `contracts/sidecar-protocol/**`, then filter `.schema.json`.
- Primary Member Set: `common`, `envelope`, `errors` (3); the 16 method schemas of N1; `task.finished` and `task.progress` notifications (2).
- Primary Count: 21.
- Cross-check Search Strategy or Query Expression: the literal assertion `len(list(CONTRACT_ROOT.rglob("*.schema.json"))) == 21` in `tests/sidecar/test_sidecar_contract.py`.
- Cross-check Member Set: the same tree, counted by the test.
- Cross-check Count: 21.
- Member-set Comparison: they agree. Six new method schemas give 27. The shared definitions are added to `common.schema.json`, not as new files.

### Claim N3: renderer-allowlisted methods are 13 now and 19 after

- Complete Family: `RENDERER_METHOD_ALLOWLIST` in `desktop/shared/ipc/channels.ts` (`METHOD_NAMES` minus `system.*`).
- Exhaustive Search Scope: `methodNameRecord` in `desktop/shared/protocol/v1-methods.ts`.
- Inclusion Rules: keys not starting with `system.`.
- Exclusion Rules: `system.handshake`, `system.ping`, `system.shutdown`.
- Primary Search Strategy or Query Expression: read the `methodNameRecord` keys and drop `system.*`.
- Primary Member Set: the 16 keys of N1 without the three `system.*` keys, which leaves 13 (`task.cancel` remains).
- Primary Count: 13.
- Cross-check Search Strategy or Query Expression: `expect(methods).toHaveLength(13)` in `tests/desktop/shared/ipc/channels.test.ts`, and `METHOD_NAMES.length - 3` in `tests/desktop/contracts/protocol-v1.contract.test.ts`.
- Cross-check Member Set: the allowlist as asserted.
- Cross-check Count: 13.
- Member-set Comparison: they agree. After the change the count is 19, because none of the 6 new methods is `system.*`.

### Claim N4: sidecar Python modules are 9 now and 11 after

- Complete Family: `quicken_helper/sidecar/*.py`.
- Exhaustive Search Scope: that directory, non-recursive (the test uses `PACKAGE_DIR.glob("*.py")`).
- Inclusion Rules: `.py` files directly in the package.
- Exclusion Rules: none.
- Primary Search Strategy or Query Expression: glob `quicken_helper/sidecar/*.py`.
- Primary Member Set: `__init__`, `__main__`, `context`, `dispatcher`, `framing`, `handlers_match`, `handlers_session`, `payloads`, `tasks`.
- Primary Count: 9.
- Cross-check Search Strategy or Query Expression: `assert len(files) == 9` in `tests/sidecar/test_sidecar_main.py`, `test_sidecar_modules_import_no_network_or_schema_module`.
- Cross-check Member Set: the same directory, counted by the test.
- Cross-check Count: 9.
- Member-set Comparison: they agree. Adding `handlers_orders.py` and `payloads_orders.py` gives 11.

## Testing Implications

Python (pytest, mirrored under `tests/orders/`, `tests/orders/matching/`, `tests/sidecar/`):

- Model: one test per invariant, covering pass, fail, and unverified-when-omitted. The `float` rejection is tested.
- Hypothesis properties on the pure functions:
  - a consistent generated order always constructs, and perturbing any one amount by `Decimal("0.01")` raises;
  - matcher output is invariant under input permutation;
  - no `transaction_key` appears twice;
  - every auto pair has an exact sign-adjusted amount and a date in the window;
  - no target of an order before `sync_start` appears;
  - every target with two or more candidates across orders is in the reviews;
  - pinned manual pairs are preserved.
  Use `derandomize=True`, `database=None`, and `deadline=None`.
- Repository: upsert is idempotent, a changed hash replaces children, and money round-trips as `Decimal`. These run on child 1's in-memory SQLite factory. Postgres variants are marked `integration`.
- QIF source: inline QIF text through a patched `open_for_read`; zero-transaction detection; transfer and sentinel exclusion.
- Sidecar:
  - handler tests with an in-memory orders service fake and `InlineExecutor`;
  - new examples for 6 methods, which is 13 files: a request and a response each, plus `orders.match.run.finished.json`;
  - extend `D3_METHODS`, `LONG_RUNNING`, `drive_all_methods`, the schema-count assertion (27), and the module-count assertion (11).

TypeScript (Jest, under `tests/desktop/renderer/orders/`):

- reducer and format unit tests;
- `OrdersView` tests with `FakeQuickenHelperApi`;
- registry tests;
- `methodFixtures` entries in the contract test;
- the count updates in `v1-methods.test.ts` (22) and `channels.test.ts` (19);
- `app.test.tsx` still asserts 2 status listeners.

## Pre-Mortem

- **Review checklists:** A reviewer can block on a `# noqa` or `# type: ignore` that does not match `.claude/rules/python-suppressions.md`. SQLAlchemy Core typing under Pyright strict is the likely source. Mitigation: wrap untyped results behind small typed row-mapping helpers. Each class and function carries the required docstring and loop and branch intent comments.
- **Coverage:** The per-modified-file gate binds on `context.py`, `dispatcher.py`, `app.tsx`, and `useSidecarTask.ts` as well as on new files. A Phase 0 baseline records their per-file figures from `artifacts/python/coverage.json` and the Jest summary. New branch-heavy files (`assign.py`, `invariants.py`) get explicit branch tests. The plan names the dotted modules for `--cov`.
- **Mirror parity:** Hand-written protocol types must stay equal to the schemas. The TypeScript `methodFixtures` mapped type and the Python `D3_METHODS` list are the two mirrors. Both, the 13 example files, and the four count pins (N1–N4) update in one task. No file under `.claude/` or `extensions/` is touched, so no harness mirror applies.
- **File size:** `quicken_helper/sidecar/payloads.py` (490 lines) and `tests/sidecar/test_sidecar_contract.py` (395 lines) are near or approaching the 500-line guidance tier. New readers and serializers go in `payloads_orders.py`, and order contract cases may go in a new `tests/sidecar/test_sidecar_orders_contract.py`. No `config/file-size-baseline.json` entry is added.
- **Test isolation:** Tests must not create a database file. Unit tests use in-memory SQLite through child 1's factory, with a new engine per test. QIF input stays inline, and the clock is injected for `imported_at`.
- **CI-only behavior:** Postgres-backed repository tests are `integration`-marked and run only in CI. Windows-only Pyright platform pinning applies. `Desktop packaging smoke` freezes the sidecar with PyInstaller, so the import of `sqlalchemy` from `quicken_helper/orders/` must resolve in the frozen build. That bundling belongs to child 1, but child 3's handshake still has to succeed in that job. The `Privacy scan` job flags any committed `.qif`, `.csv`, or `.db` file and any Luhn-valid digit run.
- **Evidence:** Gate evidence goes under `.dev/active/0064-order-model-matcher/evidence/<kind>/`, with clock-read UTC stamps in file names. The Phase 0 child 1 binding record goes under `evidence/baseline/`. Evidence files must not contain synthetic-looking numeric identifiers or absolute host paths.

## Automation Feasibility

The feature can be built and verified without any third-party user interface or human interaction:

- Python behavior is tested with in-memory inputs and fakes.
- The renderer is tested in jsdom with `FakeQuickenHelperApi`.
- Contract tests read committed JSON.
- Postgres tests run in CI.

Two items need owner input, but neither blocks execution: confirming the credit-card sign convention against a real Quicken export, and the open decisions below. The defaults recommended here allow execution to proceed.

## Open Decisions

1. **Credit-card sign.** The recommended convention treats a charge as negative in both `Bank` and `CCard` registers. The repository does not verify the `CCard` case; the owner confirms it from a private export.
2. **Discounts and partial payments.** E6 lists subtotal, tax, shipping, fees, and total. The recommendation adds a `discounts` field and a `charges_complete` flag so that orders paid partly by gift card or points do not fail the `charges_total` check. This refines E6 fields and requires a note in the epic narrative.
3. **Refund window.** The recommendation anchors the window on `refund_date` and flags refunds without a refund date instead of matching them. E6 states the 5-day window only for order dates.
4. **Charge window.** E6 anchors the window on the order date. A per-shipment charge can post more than 5 days after the order date. Extending the window by a known `charge_date` would contradict E6 unless the epic is updated, so the recommendation keeps E6 and lets such charges fall into `no_candidate` review.
5. **Same-order equal-amount components.** Approach A assigns them deterministically. The alternative is to flag them too.
6. **Manual pair constraints.** Does the date window apply to a manual pair, or only the amount and sign?
7. **QIF without account blocks.** Should child 3 extend the parser to accept a bare `!Type:` register, or only report the condition? The recommendation is to report it, because changing the parser is out of scope.
8. **Import filtering.** Should `OrderImportService` also skip orders before `sync_start`? The matcher excludes them in either case.
9. **`order_key` form.** One text key or the `retailer` and `order_id` pair in payloads.
