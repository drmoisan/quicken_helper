# Upstream Reconciliation (coordinator instruction for P0-T1)

Timestamp: 2026-12-05T13-46
Plan: `.dev/active/0070-probe-view-grocery-baseline/plan.2026-12-03T12-09.md` (version 1.5, written before children #63, #64, #66, and #67 executed)
Tree: integration tip of `epic/all-in-one-helper-integration`; `BASE` equals `HEAD`.
Companion: `upstream-binding-map.<timestamp>.md` in this folder (greatest stamp).

Each entry states the plan task, what the plan assumes, what exists on this tree, and the minimal plan change. The plan file was not edited. No upstream capability was stubbed or re-implemented. `premise_falsified` is not recorded: every capability of P0-T1 exists, in some cases in a different form.

Severity: `blocking` means the task cannot meet its acceptance as written; `adjust` means the task text needs a correction that does not change its outcome; `none` means no conflict was found.

## Conflicts with the merged interfaces

### R-01 Migration registration and its pinned tests (blocking)

- Plan task: P3-T1.
- Plan assumes: the grocery migrations are "registered through the E2 registration named" in the binding map, with file set `quicken_helper/grocery/repository.py` and `tests/grocery/test_grocery_repository.py` only.
- What exists: registration is the explicit tuple `MIGRATION_PROVIDERS` in `quicken_helper/storage/catalog.py`, which holds `catalog.register`, `orders_migrations.register`, and `categorization_migrations.register`. Upstream packages keep the frozen DDL in a `migrations.py` module with a `register(registry)` function. Pinned tests: `test_migration_providers_is_explicit_tuple` and `test_build_registry_registers_core_v1` in `tests/storage/test_storage_catalog.py` (exact tuple, and the exact set of downstream packages); `test_sqlite_default_opens_default_file_and_reports_ready` in `tests/storage/test_storage_selection.py` (exact applied `SchemaVersion` list); and, in the CI-only integration lane, the applied-version assertions of `tests/storage/test_storage_postgres_integration.py`.
- Minimal plan change: P3-T1 adds `quicken_helper/grocery/migrations.py` (frozen DDL, package `quicken_helper.grocery`, `depends_on` the core package) with `tests/grocery/test_grocery_migrations.py`; edits `quicken_helper/storage/catalog.py` to append `grocery_migrations.register` to `MIGRATION_PROVIDERS`; and names the four pinned tests above with disposition "updated because the provider tuple and the applied version list grow". `quicken_helper/storage/catalog.py` joins the modified-file lists of P0-T4 (baseline per-file coverage) and P6-T5. The plan does not name the pinned test today.

### R-02 Decimal column behavior (adjust)

- Plan task: P3-T1, P1-T5.
- Plan assumes: "money in the E2 decimal representation".
- What exists: `ExactDecimal(precision, scale)` raises `InvalidMoneyValueError` for a value that needs rounding at the column scale and `TypeError` for a non-`Decimal`. Upstream uses precision 18 with scale 2 for money and scale 4 for quantities.
- Minimal plan change: P3-T1 states the scale of each grocery column: scale 2 for the bucket and line amounts (already quantized to cents by FR-23), and a wider scale for baseline unit prices and cached BLS values, which are not cent amounts.

### R-03 Grocery settings keys (blocking)

- Plan task: P3-T4 (and FR-11, FR-17, FR-19, FR-20).
- Plan assumes: an E3 accessor "that admits new typed keys with defaults", read by `grocery_settings.py` with no upstream file in the task's file set.
- What exists: `quicken_helper.settings.model.GrocerySettings` holds `analysis_enabled` only. `_parse_small_sections` in `quicken_helper/settings/validation.py` reads the `grocery` section with the known-key tuple `("analysis_enabled",)`, so any other grocery key is a validation error. `settings_to_document` emits only `analysis_enabled`. The contract `contracts/sidecar-protocol/v1/common.schema.json` defines `grocery` in `settings` and `settings_changes` with `additionalProperties` false and that one property, and `SettingsDocument` in `desktop/shared/protocol/v1-methods.ts` types `grocery` with that one member.
- Minimal plan change, one of two options for the planner:
  - Option A (storable settings, as the spec states): P3-T4 edits `quicken_helper/settings/model.py`, `quicken_helper/settings/validation.py`, both `grocery` objects of `common.schema.json`, the settings examples, and `SettingsDocument` and `SettingsChanges` in `v1-methods.ts`, and names every existing settings test that asserts the document shape. This contradicts the P4-T2 acceptance "no existing method schema differs from `BASE`" for `common.schema.json`, so that acceptance needs the exception stated.
  - Option B (no upstream edit): `grocery_settings.py` reads `analysis_enabled` from `Settings.grocery` and serves the other five values as fixed defaults derived from `resolve_data_dir`; the P3-T4 acceptance "a stored non-default value of each setting is returned" is then limited to `analysis_enabled`, and the spec's five other keys are recorded as not user-settable in this child.
- This is a file-set and scope decision, so it is returned to the planner and is not decided here.

### R-04 Optional item amounts and item sequence (adjust)

- Plan task: P1-T1, P3-T2.
- Plan assumes: every `GroceryItem` amount is a `Decimal`, and an "item sequence" field exists upstream.
- What exists: `OrderItem.unit_price` and `OrderItem.line_total` are `Decimal | None`. The sequence is the zero-based tuple index of `Order.items` (`order_items.position`). The order key is the pair (`retailer`, `order_id`), and the merchant is `Order.retailer` (a lowercase retailer identifier such as `walmart`).
- Minimal plan change: P3-T2 states the disposition of an item whose `line_total` is `None` (the item cannot be bucketed; either it is omitted with a counted flag or it is returned and flagged by the analysis service) and of a `None` `unit_price`, and adds one named test for it. P3-T2 states that the item sequence is the zero-based position and the order key is `<retailer>:<order_id>`.

### R-05 Matched transaction key is per target, and matching is optional for an item (adjust)

- Plan task: P3-T2, P3-T1.
- Plan assumes: one matched transaction key per order, and upserts of summaries "keyed by transaction key".
- What exists: `order_matches` holds one row per target (`charge`, `implied`, or `refund` with a position). `matched_items(orders, matches)` assigns all items of an order to the transaction of the lowest-position charge or implied target. An order with no match contributes no item and has no categorizer result.
- Minimal plan change: P3-T2 states that the item source derives the transaction key through `matched_items` (same rule as #66) and that unmatched orders yield no grocery item; no new rule is needed for split charges because the #66 rule already picks one transaction.

### R-06 How categorizer results are stored and queried (blocking for the P3-T2 file set and tests)

- Plan task: P3-T2.
- Plan assumes: "E8 categorizer results per order item" selectable by category within a date range.
- What exists: `categorization_item_results` has primary key (`item_ref`, `definition_version`) and columns `transaction_id`, `category`, `source`, `flag_reason`, `excluded_reason`; it has no date and no order columns. `CategorizationRepository.item_results(definition_version, *, transaction_id=None)` is the only read and requires the definition version, which is `ActiveDefinition.content_hash` of the active category definition from #67 (`CategoryServices.configuration` in `quicken_helper.categories.binding`). The link to an order item is the text `item_ref` in the form `<retailer>:<order_id>:item:<position>`; refund results use `<retailer>:<order_id>:refund:<position>`. Manual corrections are stored separately (`CategorizationRepository.corrections()` returns item reference to category) and `record_correction` does not rewrite the stored result row. Results exist only for items whose matched transaction was in the loaded QIF session when `categorize.run` ran.
- Minimal plan change: P3-T2 names three upstream inputs instead of two: `OrderRepository.list_orders`, `MatchRepository.list_matches` with `matched_items`, and `CategorizationRepository.item_results` for the active definition version supplied by a callable bound in `wiring.py` to the #67 configuration. The join is in Python by `item_ref`; the date range is applied to `Order.order_date`. P3-T2 states whether a manual correction from `corrections()` overrides the stored category (recommended: yes, the same precedence as #66) and adds a named test for it, and states that `refund` references are ignored. The tests use `create_memory_database(build_registry())` with the real upstream repositories, which the binding map supports.

### R-07 Cost recording is not inside the client wrapper (blocking)

- Plan task: P3-T3.
- Plan assumes: sending "through the E8 client wrapper" is enough for "cost is recorded under E8".
- What exists: `CategorizerLlm.send` returns `LlmResponse` with `usage: TokenUsage`, or `LlmFailure`. Nothing in the client records usage or cost. `CategorizationService.run` records them: `repository.start_run(model_id)`, then `compute_cost(usage, settings.price_table, settings.model_id, settings.cache_ttl)`, then `repository.finish_run(...)`. The API key is read with `CLAUDE_API_KEY` from the credential store, and an absent key means no request.
- Minimal plan change: P3-T3 states that `judge.py` records each judgment round as a run through `CategorizationRepository.start_run` and `finish_run` with `compute_cost` (public upstream methods, no re-implementation), and adds acceptance tests: one answered request leaves one finished run row with its usage and cost; an absent Claude API key sends nothing and yields low-confidence results; an `LlmFailure` yields low-confidence results without raising. The run `status` values come from `quicken_helper.categorization.request_round.RunStatus`.

### R-08 Request builder accepts only `EligibleItem` and needs a definition and a profile (blocking)

- Plan task: P3-T3, P1-T1 (`JudgmentRequest` with exactly `description` and `merchant`).
- Plan assumes: a request can be built from a description and a merchant.
- What exists: `ClassificationRequestBuilder.build(definition, profile, groups)` takes `RequestGroup(merchant, purchase_date, items)` whose items must be `EligibleItem`. `EligibleItem` can be constructed only by `quicken_helper.categorization.exclusion.classify_item(candidate, transaction, income_categories)`, which needs the matched `ITransaction`. `build` serializes a `CategoryDefinition` into system block 1 and passes its category names to the response-schema factory, and it projects a `FamilyProfile` into the `children` list of each group. The instructions and the response-schema factory are constructor parameters intended for reuse by another classifier.
- Minimal plan change: the planner selects the binding. The option that uses the upstream builder unchanged: `judge.py` builds a `ClassificationRequestBuilder` with grocery instructions and a grocery response-schema factory, passes a two-category `CategoryDefinition` (`necessary`, `discretionary`) and an empty `FamilyProfile`, and obtains `EligibleItem` values through `classify_item`. That last step needs a transaction, which `JudgmentRequest` does not carry, so either the `GroceryJudge` port gains an opaque eligibility handle supplied by the item source, or upstream `exclusion.py` gains a second sanctioned constructor for items that already hold a stored categorizer result (an upstream edit outside this plan's file set). The executor did not choose, because passing a synthetic transaction to `classify_item` would defeat the upstream exclusion guard. The upstream response parser `parse_response` validates the category enum and `targeted_child`, so the grocery reply (classification, generic name, low confidence) needs its own parser in `judge.py`.

### R-09 Payload shape is fixed by the data-boundary guard (adjust)

- Plan task: P3-T3 acceptance "its item payload carries only `description` and `merchant`".
- What exists: the guard `assert_within_data_boundary` allows exactly `{"groups": [{"merchant", "children", "items": [{"item_id", "description"}]}]}`. The merchant is a group field, each item carries a request-local `item_id` (`i<n>`) and the description, and `children` is present (empty for an empty profile).
- Minimal plan change: the P3-T3 assertion becomes: every group has exactly the keys `merchant`, `children`, and `items`; `children` is empty; every item has exactly `item_id` and `description`; and no list entry, price, quantity, date, or order identifier appears in the message content (PD-OD-15 intent unchanged).

### R-10 BLS credential key (adjust)

- Plan task: P3-T4.
- Plan assumes: a credential named `bls-api-key`.
- What exists: `CredentialStore.get` takes a `CredentialKey(service, username)`; upstream constants follow `quicken_helper/<area>` with a fixed username. There is no BLS constant.
- Minimal plan change: P3-T4 defines one constant in `grocery_settings.py`, for example `CredentialKey("quicken_helper/bls", "api_key")`, states that `CredentialStoreUnavailableError` is read as "no key" (API v1), and adds a test for the unavailable store.

### R-11 Storage outage mapping in the grocery handlers (blocking for coverage of an error path)

- Plan task: P4-T1, P4-T2, P3-T4.
- Plan assumes: nothing; the plan has no mention of `StorageUnavailableError` or -32002.
- What exists: every upstream handler that reaches storage maps `StorageUnavailableError` through `foundation_services.storage_error_to_rpc` to -32002 with data `required` `storage` (`SidecarState.require_orders`, `handlers_categories.py`, `handlers_categorize.py`). The production database accessor `default_foundation().selector().database()` raises that error when storage is not ready.
- Minimal plan change: P4-T1 states that each grocery handler (the four synchronous methods and the start of `grocery.analysis.run`) maps `StorageUnavailableError` through `storage_error_to_rpc`, and adds `test_grocery_methods_map_storage_unavailable_to_32002` parametrized over the five methods with a fake service that raises the error. P3-T4 states that `build_grocery_service` takes the database as a lazy callable so that construction opens no connection.

### R-12 `v1-methods.ts` size (blocking for P4-T2 as written)

- Plan task: P2-T2, P4-T2.
- Plan assumes: the six `MethodMap` entries and their types are added to `desktop/shared/protocol/v1-methods.ts`.
- What exists: the file has 750 logical lines (750 line terminators, the last line terminated). The hard limit is 800. `MethodMap` uses about four lines per method plus one `methodNameRecord` line, so six methods add about 32 lines for the map alone, and the grocery result types of FR-27 (report totals, transaction rows, item rows, lists, correction result, override status, analysis finished result) and the probe finished result add an estimated 60 to 90 lines, which passes 800. Long-running methods also extend the `TaskFinishedParams` union in the same file.
- Minimal plan change: P2-T2 is feasible without a split only if the `probe.run` param and finished-result types are at most a few lines; to keep both tasks safe, P2-T2 and P4-T2 put the probe and grocery param and result types in a new type-only module (for example `desktop/shared/protocol/v1-grocery.ts`, in the `shared` layer, excluded from coverage as type-only) and add only the `MethodMap` entries, `methodNameRecord` keys, and union members to `v1-methods.ts`. That leaves `v1-methods.ts` at roughly 785 to 795 lines, above the 700-line advisory tier, so reviewers will report a non-blocking Warning; moving an existing type block (for example the categorize types) to its own module in the same task would remove the Warning but widens the task. P6-T6 already checks the 800-line limit.

### R-13 Literal counts and listener assertions (adjust)

- Plan task: P2-T1, P2-T2, P4-T1, P4-T2, P5-T4.
- Plan assumes: 16 methods, 21 schema files, allowlist length 13, sidecar module count 9, and one listener assertion in `tests/desktop/renderer/app.test.tsx`.
- What exists: 37 methods, 42 schema files, allowlist length 34, sidecar module count 17 (see the count table in the binding map). `tests/desktop/renderer/app.test.tsx` holds three assertions of `api.statusListeners.size` equal to 2 (the Merge, Orders, and Categorize view tests), and `app.status-banner.test.tsx` asserts 2 while mounted.
- Minimal plan change: the counts follow the plan's own `## Open Questions / Notes` rule (tree count plus additions): methods 38 then 43, schema files 43 then 48, allowlist 35 then 40, sidecar modules 18 then 20. P5-T4 names all three `app.test.tsx` listener assertions (each becomes 4) in place of the single test it names, and the title `METHOD_NAMES lists the sixteen v1 methods` is checked against the current title at task time. `D3_METHODS` in `tests/sidecar/sidecar_harness.py` is now assembled from several lists and sorted, with the categorize names in `tests/sidecar/categorize_methods.py`; P2-T2 states where `probe.run` and `ADDED_METHODS` go.

### R-14 `SidecarServices` and composition (adjust)

- Plan task: P3-T4, P4-T1.
- Plan assumes: a defaulted factory field `grocery_service` whose default is `quicken_helper.grocery.wiring.build_grocery_service`.
- What exists: upstream factories follow one pattern: a zero-argument default in `context.py` or the owning package that closes over `default_foundation()` with lazy accessors (`default_categorization_service`, `default_orders_backend`). `context.py` has 478 lines.
- Minimal plan change: none to the design; P4-T1 states that the default factory lives in `quicken_helper/grocery/wiring.py` (not in `context.py`, which is near the 500-line guidance tier) and reaches the database, settings, credential store, and category configuration through `default_foundation()` and `open_category_services` lazily.

## Owner decisions

### OD-A No review flags are stored on orders (none)

- Plan tasks checked: P1-T1, P1-T9, P3-T1, P3-T2.
- Finding: the plan stores its review flag and reason codes in the `flags` column of `grocery_item_analysis`, a grocery-owned table keyed by order key and item sequence. It does not add a column to `orders` or `order_items` and does not read a flag from them. The merged `orders` table has `unverified_checks` (names of invariant checks that could not be evaluated), which the plan does not use. No conflict. P3-T1 should state explicitly that no grocery migration alters an orders table.

### OD-B An order or receipt whose totals do not reconcile is not stored (none, with one clarification)

- Plan tasks checked: P1-T5, P1-T9, P3-T2.
- Finding: the merged `Order` raises `OrderInvariantError` at construction, so the item source only ever reads reconciled orders; the plan has no path that stores or repairs an order. The plan's FR-24 `mismatch` status is a different check: it compares the grocery line totals of a transaction with the sum of the grocery buckets computed by this feature and stores the grocery summary row with status `mismatch` for display as an error row. That row is a grocery analysis result, not an order or receipt.
- Clarification for the owner or planner: if decision 2 is meant to extend to derived results (a grocery summary that fails its own partition check is not stored and is reported as not analyzed), then P1-T5, P1-T9, P3-T1, FR-24, and the `mismatch_count` field of FR-27 change. As written, decision 2 names orders and receipts only, so no plan change is required.

### OD-C `OrderImportService` saves each order in its own transaction (none)

- Plan tasks checked: P3-T1, P1-T9.
- Finding: the plan does not import orders and does not call `OrderImportService`. The merged service commits one order per transaction, so a grocery analysis may observe a partially completed import; the plan's incremental mode (FR-26) analyzes the remaining items on the next run, and the busy rule (-32007) prevents an import task and the analysis task from running at the same time. No conflict. Recommended wording for P3-T1: the grocery repository commits the item rows and the summary row of one transaction key in one `Database.transaction()` block, so a cancelled run leaves no summary without its items.

## Items checked with no conflict

- `make_handler_context`, `make_dispatch_harness`, and `QueuedExecutor` exist in `tests/sidecar/sidecar_harness.py`; `Session`, `drive_all_methods`, and `LONG_RUNNING` exist in `tests/sidecar/test_sidecar_contract.py`.
- `test_services_default_to_the_module_functions`, `test_sidecar_modules_import_no_network_or_schema_module`, `test_protocol_version_stays_1_0`, and `test_each_d4_error_response_validates` exist under `tests/sidecar/`.
- The probe seam `read_bytes`, `ensure_dir`, `write_bytes`, `write_text`, and `run_probe` exists in `quicken_helper/legacy/qdx_probe.py`.
- `jest.config.cjs` builds its per-file list from `<view>ProductionFiles` arrays, as P5-T4 assumes.
- The `package:sidecar` script already carries `--collect-data quicken_helper.categories`; P5-T4 adds a second `--collect-data` token.

## Observation outside this child

- `register_category_migrations` in `quicken_helper/categories/binding.py` has the shape of a `MIGRATION_PROVIDERS` entry but is not listed in `MIGRATION_PROVIDERS`. This was not investigated further and does not affect the bindings of this child.
