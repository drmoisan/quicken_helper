# Upstream Reconciliation - Issue 66 [P0-T1]

Timestamp: 2026-12-05T09-15
Command: `git merge-base origin/epic/all-in-one-helper-integration HEAD`; `git status --porcelain`; `git ls-files tests`; Grep of `quicken_helper/`, `contracts/`, `desktop/`, and `tests/` for `categorization`, `confidence_threshold`, `CategorizationSettings`, `MIGRATION_PROVIDERS`, `storage.catalog`, `settings.model`, `settings.validation`, `common.schema`, `settings.get.response`, `settings.update.response`, `SettingsDocument`, `v1-methods`; reads of the merged code of children 1 (#63), 2 (#67), and 3 (#64)
EXIT_CODE: 0
Output Summary: BASE is 2ce2fb6e4486ac82b6dbc0833969aa880a40643d (equal to HEAD at the start). Children #63, #67, and #64 are merged. Every assumed interface has a merged counterpart; every row is BEHAVIOR-PRESERVED; no stop condition applies. `git status --porcelain` was empty before the task and lists only this file's directory after it.

## Upstream Contract Rows

| Child | Assumed interface | Merged module and symbol | Signature (merged) | Result |
|---|---|---|---|---|
| 1 | `CredentialStore.get(name)`, `set(name, value)` | `quicken_helper/credentials/store.py` `CredentialStore` | `get(key: CredentialKey) -> str \| None`, `set(key, value)`, `delete(key)`; the key is a `CredentialKey(service, name)` value, not a bare string | BEHAVIOR-PRESERVED |
| 1 | In-memory credential fake | `quicken_helper/credentials/store.py` `InMemoryCredentialStore` | same protocol; no keyring access | BEHAVIOR-PRESERVED |
| 1 | Credential key for the Claude API key (spec proposal `claude_api_key`) | `quicken_helper/credentials/store.py` `CLAUDE_API_KEY` | `CredentialKey("quicken_helper/anthropic", "api_key")`; `quicken_helper/categorization/settings.py` re-uses this constant and defines no second key | BEHAVIOR-PRESERVED |
| 1 | Typed settings accessors with section registration | `quicken_helper/settings/model.py` `CategorizationSettings`, `Settings.categorization`; `quicken_helper/settings/validation.py` `_parse_small_sections`, `settings_to_document`, `apply_changes` | There is no registration function. The section is a frozen dataclass with the two keys `model: str \| None = None` and `confidence_threshold: Decimal = Decimal("0.80")`, parsed with `FieldReader` and the checks of `quicken_helper/settings/field_checks.py`. This child extends that section in place (see Registration points). | BEHAVIOR-PRESERVED |
| 1 | Key `categorization.model_id` | merged key `categorization.model` | The merged name `model` governs. It keeps its merged representation `string or null`; `null` selects the default model ID of this child's settings defaults. | BEHAVIOR-PRESERVED |
| 1 | Key `categorization.confidence_threshold` (number) | merged key, decimal string | The merged decimal-string form is kept; the default becomes `"0.7"` (`Decimal("0.7")`). The child-1 spec allows a downstream child to refine the default. | BEHAVIOR-PRESERVED |
| 1 | Storage on SQLAlchemy 2 Core, SQLite and PostgreSQL | `quicken_helper/storage/database.py` `Database` | `Database.transaction()` context manager yielding a `Connection`; `dialect_name` | BEHAVIOR-PRESERVED |
| 1 | Ordered versioned migrations registered per child | `quicken_helper/storage/migrations.py` `Migration`, `MigrationRegistry`; `quicken_helper/storage/catalog.py` `MIGRATION_PROVIDERS`, `build_registry`, `CORE_PACKAGE` | `Migration(package, version, description, upgrade)`; `registry.register_package(package, depends_on=...)`; a provider is `register(registry) -> None` listed in `MIGRATION_PROVIDERS` | BEHAVIOR-PRESERVED |
| 1 | Money as `Decimal`; cost NUMERIC on PostgreSQL and text on SQLite | `quicken_helper/storage/types.py` `ExactDecimal(precision, scale)` | Decimal-only bind, rejects rounding | BEHAVIOR-PRESERVED |
| 1 | In-memory SQLite for unit tests | `quicken_helper/storage/database.py` `create_memory_database(registry, clock=)` | applies the registry; caller disposes `database.engine` | BEHAVIOR-PRESERVED |
| 1 | Idempotent write helper | `quicken_helper/storage/upsert.py` `upsert` | `upsert(connection, table, rows, *, key_columns, update_columns=None)` | BEHAVIOR-PRESERVED |
| 1 | Lazy foundation accessors of the sidecar | `quicken_helper/sidecar/foundation_services.py` `default_foundation()`, `default_read_settings` | `.settings_store()`, `.credential_store()`, `.selector().database()`; nothing opens at import | BEHAVIOR-PRESERVED |
| 1 | `clock` and `id_factory` parameter pattern | `quicken_helper/storage/selection.py` `StorageSelector`; `quicken_helper/orders/repository.py` `OrderRepository(database, clock=)` | keyword parameters with production defaults | BEHAVIOR-PRESERVED |
| 1 | Integration marker and PostgreSQL engine fixture | `pyproject.toml` marker `integration`; `tests/storage/test_storage_postgres_integration.py` fixture `engine` | module-local fixture; the launcher excludes the `integration` lane | BEHAVIOR-PRESERVED |
| 2 | `CategoryDefinition` loader with ordered categories and `version` | `quicken_helper/categories/model.py` `CategoryDefinition`, `Category(name, description, rule)`, `category_names()`; `quicken_helper/categories/working_copy.py` `CategoryConfiguration.active -> ActiveDefinition(definition, content_hash, source, recorded_at)`; `quicken_helper/sidecar/handlers_categories.py` `category_services(context)` | The version is `ActiveDefinition.content_hash`. | BEHAVIOR-PRESERVED |
| 2 | `FamilyProfile` with `age_at(label, purchase_date)` | `quicken_helper/categories/profile.py` `FamilyProfile(schema_version, children, celebration_dates)`, `ChildProfile(label, gender, birth_date)`, `Gender`, `age_at(birth_date, on)`, `project_for_llm(profile, purchase_date) -> tuple[LlmChild(label, age, gender)]` | `project_for_llm` omits a child not yet born and sorts by label; `age_at` takes the birth date, not the label | BEHAVIOR-PRESERVED |
| 2 | Family profile read | `quicken_helper/categories/binding.py` `CategoryServices.profile_store.load()` | returns a parse result holding the profile | BEHAVIOR-PRESERVED |
| 2 | Date-rule engine `evaluate(purchase_date, profile, attributes) -> DateRuleOutcome` | `quicken_helper/categories/date_rules.py` `evaluate_date_rules`, `ItemAttributes(target_child: str \| None, event_hosting: bool)` | returns `CategoryDecision`, `ReviewFlag`, or `NoDecision`; the LLM value `none` of `targeted_child` maps to `None` | BEHAVIOR-PRESERVED |
| 3 | `Order`, `OrderItem`, refunds, retailer, order date | `quicken_helper/orders/model.py` `Order`, `OrderItem(description, quantity, unit_price, line_total, item_tax, returned)`, `OrderRefund(item_position, amount, refund_date)` | keyword-only frozen dataclasses; `Order.retailer` is the merchant and `Order.order_date` the purchase date | BEHAVIOR-PRESERVED |
| 3 | Persisted matches to QIF transactions | `quicken_helper/orders/match_repository.py` `MatchRepository.list_matches() -> MatchRow(target: TargetRef, transaction_key, account, transaction_date, transaction_amount, status)`; `quicken_helper/orders/matching/targets.py` `TargetRef(retailer, order_id, kind, position)`; `quicken_helper/orders/repository.py` `OrderRepository.get_order`, `list_orders` | The stored row holds no category or split; the handler joins `list_matches()` with the loaded QIF transactions (`QifTransactionSource.from_transactions(...).read()`, keyed by `transaction_key`) to give the exclusion function the matched `ITransaction`. | BEHAVIOR-PRESERVED |
| 3 | Protocol identifier of a transaction | `quicken_helper/orders/transactions.py` `transaction_key` | `transaction_id` on the protocol is the 64-hex `transaction_key` | BEHAVIOR-PRESERVED |
| 3 | Protocol identifier of an item | none merged (items are addressed by position in an order) | `item_ref` is defined by this child as `<retailer>:<order_id>:item:<position>` and, for a refund, `<retailer>:<order_id>:refund:<position>`; both are stable across runs | BEHAVIOR-PRESERVED |
| 3 | Item-to-transaction relation | `TargetRef.kind` in `charge`, `refund`, `implied` | The items of an order belong to the transaction of its lowest-position matched `charge` or `implied` target; a `refund` target's transaction carries that refund, which inherits the category of the item at `item_position`. | BEHAVIOR-PRESERVED |
| - | Transfer and income tests | `quicken_helper/controllers/transfer_guard.py` `holds_transfer(txn)`; `quicken_helper/data_model/q_wrapper/q_category.py` `QCategory.income_category` | `DataSession` holds no QIF category list, so the income set is empty unless a caller supplies `QCategory` objects | BEHAVIOR-PRESERVED |

Upstream fakes: `InMemoryCredentialStore` (production module), `tests/sidecar/categories_fakes.py` `CategoryServicesFactory`, `tests/sidecar/orders_harness.py` (`memory_backend`, `seed`, `qif_txn`, `loaded`), and `tests/orders/strategies.py` exist. The fake `CategorizerLlm` and the synthetic profile, definition, and order builders of this child live in `tests/categorization/fakes.py`.

## Base-Name Collisions (`git ls-files tests`)

Checked names: `fakes`, `test_normalize`, `test_costing`, `test_settings`, `test_exclusion`, `test_boundary`, `test_request_builder`, `test_response_parser`, `test_anthropic_adapter`, `test_repository`, `test_service`, `test_pipeline`, `categorize_harness`, `test_categorization_pipeline`. The only match is `tests/controllers/test_pipeline.py`, so the pipeline tests are in `tests/categorization/test_categorization_pipeline.py`. No other new module is renamed. `tests/orders/test_migrations.py` exists; this plan creates no `test_migrations.py`.

## Shared Pins (integration-branch values)

| Pin | Current value | Asserting test | Value after this child |
|---|---|---|---|
| `D3_METHODS` in `tests/sidecar/sidecar_harness.py` | 31 names; comment "The 31 request methods" | `tests/sidecar/test_sidecar_dispatcher.py::test_handshake_lists_sorted_d3_methods`; `tests/sidecar/test_sidecar_contract.py::test_contract_completeness`, `::test_dispatcher_messages_validate` | 37 names |
| `LONG_RUNNING` in `tests/sidecar/test_sidecar_contract.py` | 7 names | `test_contract_completeness` | 8 names (adds `categorize.run`) |
| Schema-count assertion of `test_contract_completeness` | `== 36` | `test_contract_completeness` | `== 42` |
| `drive_all_methods` | drives the 31 methods | `test_dispatcher_messages_validate` | drives 37 |
| Module count of `test_sidecar_modules_import_no_network_or_schema_module` in `tests/sidecar/test_sidecar_main.py` | `len(files) == 15` | same test | `== 17` |
| `methodNameRecord`, `MethodMap` in `desktop/shared/protocol/v1-methods.ts` | 31 keys | `tests/desktop/shared/protocol/v1-methods.test.ts` "METHOD_NAMES lists the thirty-one v1 methods"; `tests/desktop/contracts/protocol-v1.contract.test.ts` (fixture key set equals `METHOD_NAMES`) | 37 keys |
| v1-methods count test | title "METHOD_NAMES lists the thirty-one v1 methods", `expectedCount` 31 | same test | count-free title, 37 |
| Channels allowlist count in `tests/desktop/shared/ipc/channels.test.ts` | `toHaveLength(28)` in "isAllowedMethod accepts every allowlisted method" | same test | 34 |
| `methodFixtures` in `tests/desktop/contracts/protocol-v1.contract.test.ts` | 31 entries | "every method has a fixture" assertion over `METHOD_NAMES` | 37 entries |
| `contracts/sidecar-protocol/v1/examples/system.handshake.response.json` | 31 method names | both contract tests | 37 names |

Size facts for the [P4-T3] contingency: `tests/sidecar/sidecar_harness.py` has 508 lines, `tests/sidecar/test_sidecar_contract.py` 471, and `tests/desktop/contracts/protocol-v1.contract.test.ts` 626; all three are at or near the 500-line guidance tier, so the contingency of [P4-T3] applies.

## Registration points

| Row | File | Symbol | Edit this child needs |
|---|---|---|---|
| a | `quicken_helper/storage/catalog.py` | `MIGRATION_PROVIDERS` | add `categorization_migrations.register` and its import ([P3-T1]) |
| b1 | `quicken_helper/settings/model.py` | `CategorizationSettings`, `Settings.categorization` | the section class becomes the nine-key class of `quicken_helper/categorization/settings.py` (re-exported under the same name); default threshold `Decimal("0.7")` |
| b2 | `quicken_helper/settings/validation.py` | `_parse_small_sections`, `settings_to_document` | parse, validate, and serialize the nine keys through the functions of `quicken_helper/categorization/settings.py` |
| b3 | `quicken_helper/settings/__init__.py` | export of `CategorizationSettings` | NONE (the exported name is unchanged) |
| b4 | `contracts/sidecar-protocol/v1/common.schema.json` | `$defs.settings.properties.categorization`, `$defs.settings_changes.properties.categorization` | add the seven new keys (required in the document, optional in the changes) and a `categorization_price_entry` definition; `model` and `confidence_threshold` unchanged |
| b5 | `contracts/sidecar-protocol/v1/examples/settings.get.response.json` | `categorization` object | threshold `"0.7"` and the seven new keys with defaults |
| b6 | `contracts/sidecar-protocol/v1/examples/settings.update.response.json` | `categorization` object | same as b5 |
| b7 | `desktop/shared/protocol/v1-methods.ts` | `SettingsDocument.categorization` | add the seven new keys (`SettingsChanges` follows through `Partial`) |

Pinning tests (Grep of `tests/` for the symbol, module, and file name of each row with an edit):

| Row | Test | Disposition | Assertion |
|---|---|---|---|
| a | `tests/storage/test_storage_catalog.py::test_migration_providers_is_explicit_tuple` | UPDATED | `assert providers == (catalog.register, orders_migrations.register)` (exact tuple) |
| a | `tests/storage/test_storage_catalog.py::test_build_registry_registers_core_v1` | UPDATED | `assert {m.package for m in ordered[1:]} == {"quicken_helper.orders"}` (exact set) |
| a | `tests/storage/test_storage_catalog.py::test_core_migration_creates_storage_identity` | UNCHANGED | asserts the `storage_identity` columns only |
| a | `tests/storage/test_storage_selection.py::test_sqlite_default_opens_default_file_and_reports_ready` | UPDATED | `assert status.schema_versions == (SchemaVersion("quicken_helper.orders", 1), SchemaVersion(CORE_PACKAGE, 1))` (exact tuple) |
| a | `tests/storage/test_storage_postgres_integration.py::test_postgres_migrations_apply_once` | UPDATED (integration lane; edited, not run locally) | exact applied list and tuple of core and orders versions |
| a | `tests/orders/test_migrations.py` (every test), `tests/categories/test_categories_binding.py::test_register_category_migrations_applies_with_core`, `tests/storage/test_storage_selection_identity.py`, `tests/storage/test_storage_engines.py`, `tests/storage/selection_fakes.py`, `tests/storage/test_storage_postgres_container.py`, `tests/orders/conftest.py`, `tests/sidecar/orders_harness.py` and the sidecar orders tests that use it | UNCHANGED | assert by membership or do not assert the provider tuple |
| b1 | `tests/settings/test_settings_model.py` (the default test at lines 48-49) | UPDATED | `assert settings.categorization.confidence_threshold == Decimal("0.80")` (exact default) |
| b1, b2 | `tests/settings/test_settings_validation.py::test_settings_to_document_round_trips` | UPDATED | `assert serialized == document` with `_full_document()` holding two `categorization` keys (exact key set) |
| b1, b2 | `tests/settings/test_settings_validation.py` (every other test), `tests/settings/test_settings_store.py` (every test) | UNCHANGED | assert values this child does not change (`model`, a non-default threshold, invalid thresholds, boundaries `"0"` and `"1"`, `{"categorization": {"model": ""}}` invalid) |
| b1, b2 | `tests/sidecar/test_sidecar_settings_handlers.py`, `tests/sidecar/test_sidecar_settings_orders_refresh.py`, `tests/sidecar/test_sidecar_foundation_services.py`, `tests/credentials/test_credential_policy.py`, `tests/credentials/test_credential_store.py`, `tests/sidecar/orders_harness.py`, `tests/storage/selection_fakes.py` | UNCHANGED unless a test compares a whole settings document with a literal; each is in the [P1-T3] selection and any exact-document assertion found failing is UPDATED for the added keys |
| b4, b5, b6 | `tests/sidecar/test_sidecar_contract.py::test_contract_completeness`, `::test_dispatcher_messages_validate`, and the example-validation tests | UNCHANGED | validate examples against schemas; both sides change together |
| b4 | `tests/sidecar/test_sidecar_orders_schema.py` | UNCHANGED | reads `common.schema.json` for the orders definitions only |
| b7, b4 | `tests/desktop/contracts/protocol-v1.contract.test.ts` (settings fixture, line 162) | UPDATED | `categorization: { model: null, confidence_threshold: "0.80" }` (exact fixture object typed as `SettingsDocument` and validated against the schema) |
| b7 | `tests/desktop/renderer/settings/settings-fixtures.ts` and the other TypeScript tests that import `v1-methods` | UNCHANGED unless the type check reports a missing key of `SettingsDocument.categorization`; a reported fixture is UPDATED with the added keys |

## Design Notes Recorded for Later Tasks

- `CategorizationService` receives session-dependent inputs (matched transactions with their `ITransaction`, the active definition and its `content_hash`, the family profile, the income set) from the handler at call time; `default_categorization_service()` builds it from the lazy foundation accessors and holds no state.
- No personal data: every value in this artifact is a symbol name or a synthetic identifier.
