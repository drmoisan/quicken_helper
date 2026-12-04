# probe-view-grocery-baseline — Spec

- **Issue:** #70
- **Parent (optional):** epic #62 (all-in-one-helper), child 8; integration branch `epic/all-in-one-helper-integration`
- **Owner:** repository owner
- **Last Updated:** 2026-12-03
- **Status:** Ready for planning
- **Version:** 1.0
- **Work Mode:** full-feature
- **Research:** `.dev/active/0070-probe-view-grocery-baseline/research/research.2026-12-03T17-15.md` (authoritative findings; adopted except where `## Recorded Planner Decisions` states an override)
- **Epic decisions implemented:** E11 (Probe view and grocery baseline), E12 (sidecar protocol additions), E14 (desktop views for child 8)
- **Epic decisions consumed:** E1 (package layout, `quicken_helper/grocery/`), E2 (storage and migrations), E3 (settings and credentials), E6 (order model and items), E8 (categorizer results, LLM client wrapper, request builder, cost recording)

## Overview

The QDX probe (`python -m quicken_helper.legacy.qdx_probe`, inputs `--qdx`, `--data_model`, `--out`) is the only remaining command-line function without a desktop view. Grocery purchases categorized `Food: Groceries` are one undivided amount, so the owner cannot see which part of grocery spend was necessary at a baseline price, which part was premium paid above that baseline, and which part was discretionary.

This feature adds:

1. A Probe view that exposes exactly the function of the QDX probe CLI, backed by a long-running sidecar task that calls the existing `run_probe`.
2. A grocery analysis package, `quicken_helper/grocery/`, that classifies grocery items, resolves a baseline price per unit, and splits the grocery pre-tax subtotal into necessary-at-baseline, premium, and discretionary buckets in exact `Decimal` arithmetic.
3. An in-app grocery report view under `desktop/renderer/grocery/`. Quicken keeps `Food: Groceries`; nothing is exported.
4. Additive sidecar methods `probe.run`, `grocery.analysis.run`, `grocery.report.get`, `grocery.lists.get`, `grocery.lists.correct`, and `grocery.overrides.status`, with `protocol_version` unchanged at `1.0`.

## Owner Rules Applied

The Owner Rules of `.dev/epics/all-in-one-helper/epic.md` are binding. In this feature they mean:

- All fixtures, examples, list content, override tables, and evidence are synthetic. No real names, store locations, order numbers, payees, amounts, receipts, credentials, tokens, host user names, or absolute host paths appear in the repository.
- The baseline override table, the working list file, the database, and any BLS API key live outside the repository (user data directory or the E3 credential store).
- The LLM receives only the item description and the merchant name for grocery judgment.
- Every amount is a `decimal.Decimal` in Python and a fixed-point decimal string across the sidecar protocol. Binary floating point never holds money.
- No prompt blocks processing. Uncertain results carry a review flag.

## Functional Requirements

### Probe

- **FR-1.** The sidecar exposes the long-running method `probe.run` with params `qdx_path` (string, required), `data_model_path` (string, optional), and `out_path` (string, optional). The handler lives in a new module `quicken_helper/sidecar/handlers_probe.py` and is registered in `Dispatcher` through one additional handler table, so the handshake `methods` list includes `probe.run`.
- **FR-2.** The `probe.run` operation calls the existing `quicken_helper.legacy.qdx_probe.run_probe` through a new defaulted `SidecarServices` field (default `run_probe`). `quicken_helper/legacy/qdx_probe.py` is not modified, and the CLI `main` behavior is unchanged.
- **FR-3.** Before starting a task, the handler checks the QDX path with `SidecarServices.path_exists`. A missing QDX file is rejected synchronously with error -32003 and `data = {"path": <qdx_path>, "reason": "not_found"}`; no task starts. This is the protocol equivalent of the CLI's `QDX not found: <path>` message and exit code 2.
- **FR-4.** A `data_model_path` that does not exist is passed through to `run_probe`, which reports `(no QIF provided)`, matching the CLI.
- **FR-5.** The `task.finished` result of `probe.run` contains `report_text` (the exact string returned by `run_probe`), `report_path` (string or null), `artifacts_dir` (string or null), and `artifacts` (array of string). `report_path` and `artifacts_dir` follow the CLI derivation: an `out_path` ending in `.txt` (case-insensitive) yields that path and its parent; any other `out_path` yields `<out_path>/qdx_probe_report.txt` and `<out_path>`; no `out_path` yields null for both.
- **FR-6.** `OSError` raised by `run_probe` maps to -32003 and any other exception (including `zipfile.BadZipFile`) maps to -32603 through the existing `error_for_exception`. The operation calls `check_cancelled` once before `run_probe`; a cancel received after the probe starts does not interrupt it (Recorded Planner Decision PD-OD-4).
- **FR-7.** The Probe view (`desktop/renderer/probe/`) has three text fields with Browse buttons: QDX file (`openFile`, filter `qdx`), data-model QIF (`openFile`, filter `qif`), and output (`saveFile`, filter `txt`; a directory path may be typed). It uses only the existing preload bridge members (`invoke`, `onNotification`, `onStatus`, `getStatus`, `openFile`, `saveFile`); the bridge is not changed. It invokes `probe.run`, shows progress, offers Cancel through `task.cancel`, displays the report text in a preformatted block, and, when an output path was given, displays the CLI summary lines `Wrote report: <path>`, `Artifacts dir: <dir>`, and `Saved <n> artifact(s).` (the last only when at least one artifact was written). It offers no function beyond the CLI.
- **FR-8.** The Probe view shows a missing-QDX error (-32003 `not_found`) as an inline message naming the path and starts no progress display.

### Grocery analysis

- **FR-9.** The package `quicken_helper/grocery/` (E1) contains pure modules separate from I/O: `model.py`, `ports.py`, `units.py`, `normalize.py`, `lists.py`, `buckets.py`, `baseline.py`, and `analysis.py` (application logic over ports); I/O modules `lists_store.py`, `overrides.py` (pure parse plus a thin read seam), `bls.py`, and `repository.py`; and thin upstream adapter modules (FR-31). The default list file is `quicken_helper/grocery/data/grocery-lists.default.json`.
- **FR-10.** Analysis applies only to order items (E6) whose categorizer result (E8) is `Food: Groceries`. Returned items are excluded (PD-OD-13). Items are processed in stored item sequence within each order.
- **FR-11.** The setting `grocery.analysis_enabled` (E3, boolean, default `true`) controls analysis. When it is `false`, `grocery.analysis.run` finishes with `status: "disabled"`, analyzes no item, makes no judgment request, and performs no price lookup. No setting value, missing list, missing override table, or price-source failure ever produces a user prompt.
- **FR-12.** Normalization lowercases, collapses whitespace, strips punctuation except `/` and `.` inside numbers, removes size tokens, and removes modifier tokens (`modifiers`, default `organic`) and premium-brand tokens (`premium_brands`, empty by default) so that an organic or premium-brand item maps to its conventional or necessary equivalent.
- **FR-13.** Classification precedence per item: (a) deposit detection (FR-15); (b) list match against necessary and discretionary entries by canonical name and aliases, longest alias wins, tag `List`; (c) otherwise judgment through the `GroceryJudge` port, tag `Judgment`. Every classified item carries exactly one source tag, `List` or `Judgment`.
- **FR-14.** Judgment results are cached by normalized description, merchant, and list version. A judgment returns a classification, an optional generic item name, and a low-confidence flag; the generic name is mapped to a list entry deterministically by `lists.py`. A low-confidence judgment sets a review flag and does not prompt.
- **FR-15.** A description that matches a `deposit_patterns` entry is a deposit. A deposit inherits the classification of the nearest preceding non-deposit grocery item of the same order in item sequence, and its source tag is that item's tag. An inherited necessary deposit is valued at price paid with zero premium; an inherited discretionary deposit is discretionary. A deposit with no preceding grocery item is flagged and treated as necessary at price paid (PD-OD-8).
- **FR-16.** A user correction (`grocery.lists.correct`) adds the normalized description as an alias of the chosen entry, or creates a new entry in the chosen list when no canonical entry is named, writes the user-data list file, records a row in `grocery_corrections`, and changes the list version. A later analysis of the same description tags it `List`.
- **FR-17.** The working list file is copied from the default resource (read with `importlib.resources`) to the path of setting `grocery.lists_path` on first use. On load it is validated against the list-file schema (schema version 1); an invalid edit is rejected with the previous valid copy kept active and the validation error reported in the analysis result flags.
- **FR-18.** Baseline price per unit for a necessary item resolves in this order: (1) the override table entry for the item's baseline equivalent (or canonical name when no equivalent is set); (2) the BLS Average Price series mapped in the list entry, for the purchase month, else the latest earlier published month; (3) price paid, marked `estimated`, with zero premium. Each line records its baseline source (`override`, `bls`, or `estimated`) and, for `bls`, the period. Discretionary items need no baseline.
- **FR-19.** The override table is a JSON file at setting `grocery.overrides_path` in the user data directory, schema version 1: `{"schema_version": 1, "entries": [{"canonical": "...", "unit": "lb", "price": "4.10", "note": "..."}]}` with `price` as a decimal string. It is never committed. A missing table means no overrides; an invalid table is reported by `grocery.overrides.status` and ignored by resolution.
- **FR-20.** The BLS adapter (`bls.py`) uses `urllib.request` with an injected opener and a timeout. It calls API v1 without a key by default and API v2 only when the E3 credential store already holds `bls-api-key`; no key is ever required or requested. Fetched values are cached in `grocery_price_cache`; a cached period is re-requested only after `grocery.price_cache_refresh_days` (default 7). A network or parse failure falls back to the cache, then to `estimated`. Setting `grocery.price_sources.bls.enabled` (default `true`) disables the BLS step; `grocery.price_sources.bls.area_code` defaults to `0000` (U.S. city average).
- **FR-21.** Kroger is not a price source in this feature (PD-OD-5).
- **FR-22.** Unit conversion uses the closed unit table of PD-UNIT. The first size expression in the original description is parsed with `Decimal`. Mass and volume are never converted into each other. A bare `oz` is mass unless the baseline unit is a volume. Fallbacks: no size parsed and baseline unit `each` or `dozen` uses quantity as the count; otherwise the line is `estimated` with a review flag and reason `size_unparsed` or `unit_mismatch`; a fractional quantity with no parsed size is `estimated` with reason `weight_unit_unknown`.
- **FR-23.** Bucket arithmetic per line, with `actual` the line total:
  - Necessary line: `baseline_line = quantize(quantity x pack_size_in_baseline_units x baseline_unit_price)`; `necessary = min(actual, baseline_line)`; `premium = actual - necessary`; `discretionary = 0`.
  - Estimated necessary line: `necessary = actual`, `premium = 0`, `discretionary = 0`.
  - Discretionary line: `necessary = 0`, `premium = 0`, `discretionary = actual`.
  - Rounding: `quantize` is `Decimal.quantize(Decimal("0.01"), ROUND_HALF_EVEN)`, applied once, at `baseline_line` only. Intermediate conversion uses a `decimal.Context` of at least 28 digits.
  - Equivalence: `premium = actual - necessary` equals `(actual unit price - baseline unit price) x quantity` up to one rounding step when `actual > baseline_line`, and is zero when `actual <= baseline_line`. Computing premium as `actual - necessary` per line preserves the exact-sum invariant; quantizing the per-unit difference before multiplying does not (research section 3.5).
- **FR-24.** Invariants: per line, `necessary + premium + discretionary == actual`, `0 <= necessary <= actual`, `premium >= 0`; a discretionary line has zero necessary and premium; an estimated line has zero premium. Per transaction and per report, the sum of necessary, premium, and discretionary equals the grocery pre-tax subtotal, defined as the sum of grocery item line totals (PD-OD-12). The check compares independently computed sums of stored line totals and stored buckets; a mismatch stores status `mismatch`, increments `mismatch_count` in the `grocery.analysis.run` finished result, and is shown as an error row in the report view.
- **FR-25.** Results are stored through E2 migrations registered by `quicken_helper/grocery/`, with tables `grocery_item_analysis`, `grocery_transaction_summary`, `grocery_price_cache`, `grocery_judgment_cache`, and `grocery_corrections` (columns as in research section 4.5). Money columns use the E2 decimal representation and read back as `Decimal`. Writes are idempotent upserts keyed by order key plus item sequence (items) and transaction key (summaries), so a repeated run produces the same stored state.
- **FR-26.** `grocery.analysis.run` is incremental and idempotent: with `reanalyze` false it analyzes only items without a stored result for the current list version; with `reanalyze` true it recomputes the selected date range.

### Sidecar methods (E12)

- **FR-27.** The sidecar adds exactly these methods, additively, with `PROTOCOL_VERSION` unchanged at `"1.0"` and no change to any existing method:

  | Method | Kind | Params | Result / finished result |
  |---|---|---|---|
  | `probe.run` | long-running | `qdx_path`, `data_model_path`, `out_path` | `task_id`; finished: `report_text`, `report_path`, `artifacts_dir`, `artifacts` |
  | `grocery.analysis.run` | long-running | `date_from`, `date_to` (ISO dates, optional), `reanalyze` (boolean, default false) | `task_id`; finished: `status` (`completed` or `disabled`), `items_analyzed`, `transactions_analyzed`, `flagged_count`, `mismatch_count` |
  | `grocery.report.get` | synchronous | `date_from`, `date_to` (optional) | `totals` (`subtotal`, `necessary`, `premium`, `discretionary`), `transactions[]` (key, date, merchant, the bucket decimals, `status`, `items[]` with description, classification, source tag, baseline source, flags) |
  | `grocery.lists.get` | synchronous | none | `version`, `necessary[]`, `discretionary[]` (canonical with aliases) |
  | `grocery.lists.correct` | synchronous | `description`, `classification` (`necessary` or `discretionary`), `canonical` (optional) | `version`, `applied` |
  | `grocery.overrides.status` | synchronous | none | `path`, `present`, `valid`, `entry_count`, `errors[]` |

- **FR-28.** Each added method has `contracts/sidecar-protocol/v1/methods/<method>.schema.json` with `$defs` `params`, `result`, `request`, `response`, and, for the long-running methods, `finished_result` and `finished`; and examples `<method>.request.json` and `<method>.response.json`, plus `<method>.finished.json` for the long-running methods. Money fields reference `../common.schema.json#/$defs/decimal`.
- **FR-29.** Grocery handlers live in `quicken_helper/sidecar/handlers_grocery.py`, with param readers and serializers in `quicken_helper/sidecar/payloads_grocery.py`. They reach the grocery service through a new defaulted `SidecarServices` factory field, so no database, file, or network is touched at import or in tests. Unknown params return -32602. Synchronous grocery methods return -32007 while a task is running, as existing non-control methods do.
- **FR-30.** On the TypeScript side, `desktop/shared/protocol/v1-methods.ts` adds the six `MethodMap` entries and `methodNameRecord` keys with decimals typed `string`; `RENDERER_METHOD_ALLOWLIST` includes them through its existing derivation.

### Upstream bindings

- **FR-31.** `quicken_helper/grocery/ports.py` defines narrow local Protocols: `GroceryItemSource` (grocery-categorized order items with order key, item sequence, description, merchant, quantity, unit price, line total, returned flag, purchase date, and matched transaction key), `GroceryJudge` (accepts requests carrying only `description` and `merchant`), `BaselinePriceSource`, `GroceryRepository`, and `GroceryListStore`. The pure grocery core, the probe path, and the contracts depend only on these Protocols. Thin adapter modules bind them at execution time to the upstream implementations present on the integration branch: E6 items and E8 category results (item source), the E8 reusable LLM client wrapper and classification-request builder with cost recording (judge), E2 storage and migration registration (repository), and E3 settings and credential store (settings, `bls-api-key`). This spec asserts no upstream symbol name.
- **FR-32.** If at execution time an upstream capability the bindings need is absent from the integration branch (for example no categorizer result for items, no LLM client wrapper or request builder, no migration registry, no settings accessor, or no credential store), the executor stops and the orchestrator records `premise_falsified`. The executor does not stub or re-implement the missing upstream capability.

### Desktop grocery report (E14)

- **FR-33.** The grocery report view lives under `desktop/renderer/grocery/`, follows the Convert view structure (host, type-only port, adapter, reducer, view), and imports only renderer and shared modules. On open it invokes `grocery.analysis.run` once, then `grocery.report.get` after the task finishes (and immediately, to show stored results while the task runs). It shows totals for subtotal, necessary, premium, and discretionary; per-transaction rows expandable to items with classification, source tag, baseline source, and flags; mismatch rows as errors; a per-item correction control that calls `grocery.lists.correct`; and an override-table status panel from `grocery.overrides.status`. It tolerates -32007 by retrying after the running task finishes. When analysis is disabled it shows that analysis is turned off. It offers no export.
- **FR-34.** `desktop/renderer/app.tsx` adds the Probe view host and the grocery report host. `jest.config.cjs` adds explicit production-file lists for both views (type-only port files excluded), matching the existing `convertViewProductionFiles` convention.
- **FR-35.** `package.json` script `package:sidecar` adds `--collect-data quicken_helper.grocery` so the frozen sidecar contains the default list file.

## Non-Functional Requirements

- **NFR-1 Exact decimals.** Every money value and price is a `Decimal` in Python. No `float` appears in any money or price path of `quicken_helper/grocery/`, `handlers_grocery.py`, or `payloads_grocery.py`; BLS `value` strings are parsed directly into `Decimal`.
- **NFR-2 Fixed-point serialization.** Decimals cross the protocol as strings matching `common.schema.json` `$defs/decimal` (`^-?[0-9]+(\.[0-9]+)?$`), serialized with `format(value, "f")`, never in exponent form. TypeScript treats them as `string` and performs no floating-point arithmetic on them.
- **NFR-3 Test isolation.** Tests use no temporary files, no network, no real waits, and no user data directory. List and override I/O use injected read and write seams; BLS uses an injected opener with canned synthetic JSON; repository tests use in-memory SQLite (E2); the clock is injected for `fetched_at` and period selection.
- **NFR-4 Layer rules.** Desktop code obeys `.dependency-cruiser.cjs` (`renderer-only-renderer-and-shared`, `renderer-no-node-builtins`, `preload-allowed-imports`, `main-not-renderer`, `shared-no-other-layers`, `shared-no-node-or-electron`, `no-circular`); `npm run lint:arch` passes. The preload bridge is unchanged.
- **NFR-5 File size.** Every new or modified file stays at or below 800 logical lines (`## File Size Limit` of `.claude/rules/general-code-change.md`), with new modules kept under the 500-line guidance; grocery readers do not go into `quicken_helper/sidecar/payloads.py`.
- **NFR-6 Coverage.** Each new or modified production file in Python and TypeScript meets the line and branch thresholds in `## Coverage Thresholds` of `CLAUDE.md` (line >= 85%, branch >= 75%), with no production file excluded from measurement.
- **NFR-7 Platform.** Windows is the target; CI runs Python tests and the TypeScript toolchain on Windows runners. Path assertions compare against `str(Path(...))`.
- **NFR-8 Privacy.** No personal data is committed; the CI `Privacy scan` job stays green. (pending integration CI)
- **NFR-9 Typing and toolchain.** Pyright strict reports 0 errors; Black, Ruff, Prettier, ESLint, and `tsc` pass.
- **NFR-10 No new runtime dependency.** HTTP uses the standard library. `hypothesis` and `jsonschema` are existing dev dependencies.

## Inputs / Outputs

- Inputs: QDX file, optional data-model QIF, optional output path (Probe); grocery-categorized order items from E6 and E8 (analysis); working list file, override table, settings, and optional `bls-api-key` from the user data directory and credential store.
- Outputs: probe report text and optional report file and artifacts (same as the CLI); stored grocery analysis rows (E2); report view content. No QIF or Quicken output.
- Settings (E3) and defaults: `grocery.analysis_enabled` (`true`), `grocery.lists_path` (`<user data dir>/grocery/grocery-lists.json`), `grocery.overrides_path` (`<user data dir>/grocery/baseline-overrides.json`), `grocery.price_sources.bls.enabled` (`true`), `grocery.price_sources.bls.area_code` (`"0000"`), `grocery.price_cache_refresh_days` (`7`).
- Credential (E3): `bls-api-key`, optional.
- Compatibility: protocol additions are additive under E12; `protocol_version` stays `1.0`.

## API / CLI Surface

- CLI: `python -m quicken_helper.legacy.qdx_probe --qdx <file> [--data_model <file>] [--out <file.txt | dir>]`, unchanged.
- Sidecar: FR-27 table. Synthetic example of a `grocery.report.get` total: `{"subtotal": "21.82", "necessary": "15.28", "premium": "2.45", "discretionary": "4.09"}`.
- Errors: -32602 invalid params; -32003 missing QDX (`reason: "not_found"`) or I/O failure; -32007 busy; -32603 internal.

## Data & State

### Default list file (shipped, synthetic)

`quicken_helper/grocery/data/grocery-lists.default.json`, schema version 1. Its classification entries are exactly the following and no others (PD-LIST):

- Necessary: bacon; eggs (BLS `708111`, per dozen); lettuce; bell peppers; romaine hearts; baby-cut carrots; cucumber; black bean soup; pinto beans; grape tomatoes (baseline equivalent tomatoes, field grown, BLS `712311`, per lb); whole wheat bread; chicken nuggets (premium form of chicken breast; baseline equivalent chicken breast, boneless, BLS `FF1101`, per lb); hot dog buns; hamburger buns; beef burger patties (baseline equivalent ground beef 80/20, BLS `703112`, per lb).
- Discretionary: soda and soft drinks; candy; chips; desserts; sweetened breakfast cereals; non-essential frozen snacks; boxed muffin mix; sweetened rice cereal.

Non-entry fields: `modifiers` (`organic`), `premium_brands` (empty), `deposit_patterns` (`bottle deposit`, `container deposit`, `bottle dep`, `crv`). Entries other than the four mapped ones carry no BLS mapping and resolve through the override table or fall back to `estimated`. The owner may edit the user-data copy; edits are optional.

### Storage (E2 migrations owned by `grocery/`)

`grocery_item_analysis`, `grocery_transaction_summary`, `grocery_price_cache`, `grocery_judgment_cache`, `grocery_corrections`, with columns as listed in research section 4.5.

### Worked synthetic example

The research section 3.5 example (all values invented) is the reference fixture: line totals 8.58, 7.99, 3.49, 0.60, 1.16 give necessary 15.28, premium 2.45, discretionary 4.09, summing to the subtotal 21.82.

## Recorded Planner Decisions

| ID | Decision | Basis |
|---|---|---|
| PD-OD-1 | `probe.run` performs no overwrite check; existing output is overwritten as the CLI does. | Research OD-1 (CLI parity). |
| PD-OD-2 | Directory output is a typed path; the output Browse button uses `saveFile` with a `txt` filter. No directory picker and no bridge change. | Research OD-2; D7 bridge unchanged. |
| PD-OD-3 | The Probe view always shows the report text, plus the CLI summary lines when an output path was given. | Research OD-3. |
| PD-OD-4 | Cancellation is honored only before the probe starts; a later cancel lets the probe complete and report success. `run_probe` is not changed. | Research OD-4. |
| PD-OD-5 | Kroger is excluded. Classification: `scope_change`. Reason: the API needs developer registration, OAuth2 client credentials, and acceptable-use acceptance; prices are tied to a store location, which is personal data under the Owner Rules; its terms on caching could not be verified. A potential entry records a later evaluation. | Research OD-5, section 2.2, Automation Feasibility. |
| PD-OD-6 | BLS API v1 without a key is the default; v2 is used only when `bls-api-key` already exists in the E3 credential store. A key is optional and never required or requested. Classification of the optional key: `scope_change`. Cached periods refresh after `grocery.price_cache_refresh_days`; network failure falls back to the cache, then `estimated`. | Research OD-6, Automation Feasibility. |
| PD-OD-7 | Ground beef 80/20 maps to BLS `APU0000703112` (ground beef, 100% beef); the override table can replace it. | Research OD-7. |
| PD-OD-8 | Deposits inherit the class of the nearest preceding grocery item; necessary deposits at price paid with zero premium; an orphan deposit is flagged and treated as necessary at price paid. | Research OD-8. |
| PD-OD-9 | An unparseable size makes the line `estimated` with a review flag and reason code. | Research OD-9. |
| PD-OD-10 | A fractional quantity with no parsed size is `estimated` with reason `weight_unit_unknown` until E6 carries a quantity unit. | Research OD-10. |
| PD-OD-11 | ROUND_HALF_EVEN to cents, applied only at `baseline_line`; premium is `actual - necessary` per line. | Research OD-11, section 3.5. |
| PD-OD-12 | Grocery pre-tax subtotal is the sum of grocery item line totals (net of item-level discounts when E6 provides them); order-level discounts and fees are not allocated. | Research OD-12. |
| PD-OD-13 | Returned items are excluded; refunds are not analyzed. | Research OD-13. |
| PD-OD-14 | Override of research OD-14: `grocery.analysis.run` is triggered only when the grocery report view opens, not after categorization tasks. The sidecar analysis is incremental and idempotent; it returns `status: "disabled"` when the setting is off. | Planner prompt override. |
| PD-OD-15 | The judgment payload is description and merchant only; no list entries, prices, quantities, dates, or order identifiers. The generic name is mapped locally. | Research OD-15; Owner Rules. |
| PD-OD-16 | A correction rewrites the user-data list file and records a `grocery_corrections` row; later runs tag `List`. | Research OD-16. |
| PD-OD-17 | Tests pin this item's added methods as a set (a tuple of the six names that must be a subset of `D3_METHODS` and of `METHOD_NAMES`), and the existing literal counts (`D3_METHODS` comment, `test_contract_completeness` schema count, `v1-methods.test.ts` `expectedCount`, `channels.test.ts` allowlist length, `system.handshake.response.json` list) are updated in the same change. A conflict with other children's additions is expected at fan-in and is resolved on the integration branch. | Research OD-17. |
| PD-OD-18 | The override table is JSON, schema version 1, decimal-string prices, in the user data directory. | Research OD-18. |
| PD-LIST | The default list content is exactly the synthetic entries in `### Default list file`. Owner edits to the user-data copy are optional and not blocking. Classification: `scope_change`. | Planner prompt; research Automation Feasibility. |
| PD-BLS-MAP | BLS mappings ship only for items whose AP item code the research verified: eggs `708111` (per dozen), chicken breast as the baseline of chicken nuggets `FF1101` (per lb), ground beef as the baseline of beef burger patties `703112` (per lb), grape tomatoes to tomatoes field grown `712311` (per lb). All other necessary entries have no mapping. | Research recommendation 6 and Sources. |
| PD-UNIT | Closed unit table with exact `Decimal` factors: mass `oz` = 1/16 `lb`, `lb`/`lbs` = 1 `lb`, `g` = 1/453.59237 `lb`, `kg` = 1000 `g`; volume `fl oz` = 1/128 `gal`, `pt` = 1/8 `gal`, `qt` = 1/4 `gal`, `gal` = 1 `gal`, `ml` = 1/3785.411784 `gal`, `l` = 1000 `ml`; count `ct`/`count`/`each` = 1 `each`, `dozen`/`doz` = 12 `each`. Recognized size forms: `<n> <unit>`, `<n><unit>`, `<k> x <n> <unit>`, `<k> pk <n> <unit>`, `<k>-pack <n> <unit>`, `<n> ct`, `<n> count`, `dozen`, `doz`. Fallbacks per FR-22. | Research section 3.4. |
| PD-UPSTREAM | Upstream bindings are adapters over local Protocols; an absent upstream capability at execution time stops the executor with `premise_falsified` (FR-32). | Planner prompt; epic manifest. |

## Constraints & Risks

- Children 1, 2, 3, and 5 are prepared concurrently and are not on this branch; their only contract here is the epic manifest. Mitigation: FR-31 and FR-32.
- Literal method and schema counts conflict at each epic fan-in (PD-OD-17).
- BLS average prices come from a sample optimized for indexes; the report labels each baseline with its source and period.
- `find_zlib_streams` runs in linear time over the file, and the probe cannot be cancelled once started (PD-OD-4).
- A missing `--collect-data` flag makes the default list unreadable only in the frozen sidecar (FR-35).

## Implementation Strategy

- Python: `quicken_helper/grocery/` modules per FR-9; `quicken_helper/sidecar/handlers_probe.py`, `handlers_grocery.py`, `payloads_grocery.py`; new defaulted `SidecarServices` fields; dispatcher registration of the two handler tables.
- Contracts: method schemas and examples per FR-28; `system.handshake.response.json` methods list updated.
- TypeScript: `desktop/renderer/probe/` and `desktop/renderer/grocery/` (host, type-only port, adapter, reducer, params, view); `v1-methods.ts` entries; `app.tsx` hosts; `jest.config.cjs` lists.
- Packaging: `package:sidecar` `--collect-data quicken_helper.grocery`.
- Dependencies: none added.
- Logging: grocery analysis logs counts at `info` and fallbacks (`estimated`, cache fallback, invalid list or override file) at `warning`, without descriptions, amounts, or paths.
- Rollout: `grocery.analysis_enabled` turns analysis off.

## Acceptance Criteria

- [ ] For a synthetic QDX byte fixture supplied through the `read_bytes` seam, the `report_text` in the `probe.run` finished result equals the string returned by `run_probe` for the same input, verified by `tests/sidecar/test_sidecar_probe_parity.py` with a negative control that fails on a modified report.
- [ ] `tests/legacy/test_qdx_probe.py` and `tests/legacy/test_qdx_probe_cli.py` pass without modification, and `quicken_helper/legacy/qdx_probe.py` is unchanged on the branch.
- [ ] `probe.run` with a QDX path that does not exist returns error -32003 with `data` `{"path": <qdx_path>, "reason": "not_found"}` and starts no task.
- [ ] The `probe.run` finished result sets `report_path` and `artifacts_dir` by the CLI derivation for a `.txt` output, a directory output, and no output, and maps `OSError` to -32003 and `zipfile.BadZipFile` to -32603.
- [ ] Each of `probe.run`, `grocery.analysis.run`, `grocery.report.get`, `grocery.lists.get`, `grocery.lists.correct`, and `grocery.overrides.status` has a method schema, request and response examples, and a finished example for each long-running method, and every example validates in `test_every_example_validates`.
- [ ] Python contract tests (`tests/sidecar/test_sidecar_contract.py`) and TypeScript contract tests (`tests/desktop/contracts/protocol-v1.contract.test.ts`) assert that the added method names form a subset of the handshake `methods` list and of `METHOD_NAMES`, and the existing literal method and schema counts are updated in the same change.
- [ ] `PROTOCOL_VERSION` is `"1.0"` and the `system.handshake` result reports `protocol_version` `"1.0"`, and no existing method schema is modified.
- [ ] An item that matches a necessary or discretionary list entry is classified from the list with source tag `List`, and an item on neither list is classified through `GroceryJudge` with source tag `Judgment`.
- [ ] A deposit item inherits the classification and source tag of the nearest preceding non-deposit grocery item of the same order, and a deposit with no preceding grocery item is flagged and valued as necessary at price paid.
- [ ] An item described as organic maps to its conventional list entry, an item carrying a configured premium-brand token maps to its necessary entry, and chicken nuggets resolve their baseline through chicken breast, boneless.
- [ ] `grocery.lists.correct` writes the user-data list file through the injected write seam, records a `grocery_corrections` row, changes the list version, and a subsequent analysis of the same description reports source tag `List`.
- [ ] Baseline resolution returns the override table price when an entry exists, otherwise the mapped BLS value for the purchase month or the latest earlier month, otherwise price paid marked `estimated` with zero premium, and each line records its baseline source.
- [ ] The BLS adapter uses API v1 when no `bls-api-key` is stored and API v2 when one is stored, never prompts for a key, and falls back to the cache and then `estimated` on an HTTP error, malformed JSON, or a missing period.
- [ ] Unit conversion converts each pair in the closed unit table exactly in `Decimal`, refuses mass-to-volume conversion, reads a bare `oz` as `fl oz` only for a volume baseline, and produces `estimated` lines with reasons `size_unparsed`, `unit_mismatch`, and `weight_unit_unknown` for their respective inputs.
- [ ] For each necessary line, `necessary` equals `min(actual, baseline_line)` and `premium` equals `actual - necessary`, with `baseline_line` quantized once to cents with ROUND_HALF_EVEN, and the research section 3.5 synthetic example yields necessary 15.28, premium 2.45, and discretionary 4.09.
- [ ] For every analyzed transaction and for the report totals, necessary plus premium plus discretionary equals the grocery pre-tax subtotal exactly, and a forced mismatch stores status `mismatch`, increments `mismatch_count`, and is returned by `grocery.report.get`.
- [ ] `hypothesis` property tests in `tests/grocery/test_buckets_properties.py` verify per-line partition equality, `0 <= necessary <= actual`, `premium >= 0`, zero premium when actual does not exceed the baseline, discretionary and estimated line constraints, report sum equal to subtotal, invariance under permutation of lines without deposits, and deposit inheritance.
- [ ] Grocery results are written through E2 migrations owned by `quicken_helper/grocery/` and read back as `Decimal` in in-memory SQLite tests, and a repeated run produces identical stored rows.
- [ ] With `grocery.analysis_enabled` set to `false`, `grocery.analysis.run` finishes with `status` `"disabled"` and makes no judgment request and no price lookup.
- [ ] A test asserts that each judgment request sent through the `GroceryJudge` adapter carries only `description` and `merchant`.
- [ ] The grocery report view under `desktop/renderer/grocery/` invokes `grocery.analysis.run` on open, displays the subtotal, necessary, premium, and discretionary totals and per-transaction rows with source tags, shows mismatch rows as errors, submits corrections, shows override-table status, and offers no export.
- [ ] The Probe view under `desktop/renderer/probe/` accepts the QDX, data-model, and output paths through text fields and the existing `openFile` and `saveFile` bridge members, displays the report text and the CLI summary lines, shows the missing-QDX error inline, and sends `task.cancel` on Cancel.
- [ ] Each new or modified Python and TypeScript production file meets the line and branch coverage thresholds stated in `## Coverage Thresholds` of `CLAUDE.md`, read from `artifacts/python/coverage.json` and `artifacts/typescript/coverage/coverage-summary.json`.
- [ ] No money or price value in `quicken_helper/grocery/`, `handlers_grocery.py`, or `payloads_grocery.py` passes through `float`, and every protocol decimal is emitted in fixed-point form that matches `common.schema.json` `$defs/decimal`.
- [ ] Every fixture, example, list entry, and override table in the branch is synthetic, the override table and working list file are not committed, and the CI `Privacy scan` job passes. (pending integration CI)
- [ ] `npm run lint:arch` passes, the preload bridge exposes the same members as before, and no new or modified file exceeds the hard file-size limit.

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests or demos
- [ ] Behavior matches acceptance criteria on Windows
- [ ] Tests updated/added (unit and contract)
- [ ] Edge cases and error handling covered by tests
- [ ] Docs updated (`.dev/active/0070-probe-view-grocery-baseline/` links)
- [ ] Logging added per Implementation Strategy
- [ ] Python and TypeScript toolchain passes completed in the order stated in `CLAUDE.md`
