# Research: probe-view-grocery-baseline (Issue #70)

- Issue: #70 (child 8 of epic #62, all-in-one-helper)
- Branch: `feature/probe-view-grocery-baseline-70`
- Mode: preparation
- Inputs read: `.dev/epics/all-in-one-helper/epic.md` (Owner Rules, E1 to E14), `.dev/active/0070-probe-view-grocery-baseline/issue.md`, `spec.md` (draft template), `CLAUDE.md`, `AGENTS.md`, `.claude/skills/execution-environment/SKILL.md`.
- Tool limits: this agent has Read, Grep, Glob, WebFetch, and Write. Facts that need `git` or `gh` are marked "orchestrator to confirm".
- Filename: the orchestrator supplied the stamp `2026-12-03T17-15`; this agent cannot read the clock.

## 1. Current State Analysis

### 1.1 QDX probe (`quicken_helper/legacy/qdx_probe.py`)

CLI (`main`):

- argparse inputs: `--qdx` (required, `Path`), `--data_model` (optional `Path`, "Optional QIF to compare"), `--out` (optional `Path`, "Optional output report (txt) or directory").
- Missing QDX: `main` checks `args.qdx.exists()`; when false it prints `QDX not found: <path>` to stderr and calls `sys.exit(2)`. No other exit code is set explicitly; an exception inside `run_probe` propagates as a traceback (exit 1).
- It calls `run_probe(args.qdx, args.data_model, args.out)` and prints:
  - `--out` absent: the full report text to stdout.
  - `--out` ending in `.txt` (case-insensitive): `Wrote report: <out>` and `Artifacts dir: <out.parent>`.
  - `--out` otherwise (directory): `Wrote report: <out>/qdx_probe_report.txt` and `Artifacts dir: <out>`.
  - In both `--out` forms, `Saved <n> artifact(s).` when at least one artifact was written.
- The module docstring's usage line names `quicken_helper.tools.qdx_probe`, which does not exist; the real module is `quicken_helper.legacy.qdx_probe` (cosmetic; out of scope unless the spec wants it fixed).

Library entry point `run_probe(qdx: Path, qif: Path | None = None, out: Path | None = None) -> tuple[str, list[Path]]` already exists and is what `main` calls:

- Reads the file through the patchable boundary `read_bytes`; writes through `ensure_dir`, `write_bytes`, `write_text` (thin module-level seams).
- Report format (plain text built in a `StringIO`): `# QDX Probe`, `File:`, `Size:`, `SHA-256 head (first 128 bytes hex):` (the label is inaccurate: it is a hex dump, not a hash), `Entropy (global):`; a container section (`## Container: ZIP` with member lines and optional previews, `## Container: GZIP-like`, or `## Container: raw/proprietary (no ZIP/GZIP header)`); `## ASCII strings (sample)` and `## UTF-16LE strings (sample)` (25 entries each, 160 characters each); `## zlib candidates: <n> offsets` (first 20 offsets tried, decompressed blobs saved as `zlib_<OFFSET>.bin` when `out` is given); `## QIF compare` with `transactions by '^' lines: <n>` or `(no QIF provided)`.
- `out` semantics: `.txt` path writes that file and puts artifacts in its parent; any other path is treated as a directory, created with parents, and receives `qdx_probe_report.txt` plus the artifacts; `None` writes nothing.
- A `--data_model` path that does not exist is silently treated as "no QIF provided" (no error).
- Error paths inside `run_probe`: `OSError` from reads or writes propagates; a corrupt ZIP (data starting `PK\x03\x04`) raises `zipfile.BadZipFile`.
- No progress reporting and no cancellation points; `find_zlib_streams` is a pure-Python loop over every byte, so runtime grows linearly with file size.

Existing tests:

- `tests/legacy/test_qdx_probe.py`: boundary wrappers (`test_read_bytes_reads_exact_file_bytes`, `test_ensure_dir_*`, `test_write_bytes_*`, `test_write_text_*`), helpers (`test_hex_head_*`, `test_entropy_*`, `test_iter_ascii_strings_*`, `test_iter_utf16le_strings_*`, `test_is_zip_and_is_gzip_detect_headers`, `test_find_zlib_streams_and_try_decompress_at_roundtrip`, `test_preview_text_*`, `test_count_qif_transactions_counts_caret_lines`), and `run_probe` I/O (`test_run_probe_returns_report_and_no_artifacts_when_out_none`, `test_run_probe_writes_txt_and_artifacts_when_out_is_file`, `test_run_probe_writes_txt_inside_dir_when_out_is_directory`) using `_StubPath` and `_ProbeIoRecorder` in-memory seams.
- `tests/legacy/test_qdx_probe_cli.py`: scanner edge cases, raw DEFLATE fallback, `test_run_probe_reads_zip_container`, `test_run_probe_reports_gzip_header`, `test_run_probe_truncates_string_lists`, `test_main_runs_probe_and_prints_summary` (parametrized stdout, txt-file, directory; asserts exact stdout lines and the `run_probe` call arguments), `test_main_reports_missing_input` (exit code 2 and the exact stderr line).

Conclusion: `run_probe` is a callable entry point a sidecar handler can call without behavior change. No refactor is required. The handler reproduces the CLI's missing-input check synchronously (see section 4.1).

### 1.2 Sidecar (`quicken_helper/sidecar/`)

- Registration: `Dispatcher.__init__` builds `_handlers` from the four control methods plus `SESSION_HANDLERS` (`handlers_session.py`) and `MATCH_HANDLERS` (`handlers_match.py`), each a module-level `dict[str, Handler]`. `method_names` returns the sorted keys; `system.handshake` returns `{"protocol_version": PROTOCOL_VERSION, "sidecar_version", "methods": method_names}`. `PROTOCOL_VERSION = "1.0"` in `quicken_helper/sidecar/__init__.py`. A new handler module adds one `**NEW_HANDLERS` entry; the handshake list grows automatically.
- Busy gate: every non-control method returns -32007 while a task is registered (`CONTROL_METHODS`). Synchronous grocery methods are therefore rejected while `probe.run` or `grocery.analysis.run` is running; the renderer must tolerate -32007.
- `Handler = Callable[[HandlerContext, JsonObject], JsonObject | DeferredStart]` (`context.py`). `HandlerContext` holds `state: SidecarState`, `services: SidecarServices`, `tasks: TaskManager`.
- `SidecarServices` is a frozen dataclass of injectable callables with module-level production defaults (SD24); tests pass fakes. New services (probe runner, grocery service factory) are added as new defaulted fields, which is additive.
- Long-running pattern (`tasks.py`): handler validates params and preconditions synchronously, then returns `context.tasks.begin(operation)` where `operation(progress, token) -> JsonObject`. The dispatcher writes `{"task_id"}` first and starts the task after (SD4). `NotificationProgressReporter.start(total, label=...)` emits `task.progress` (`fraction` null for an unknown total); `advance` emits on integer-percent change. `error_for_exception` maps `RpcError` as raised, `OSError` to -32003, `PipelineStepError` by cause, anything else to -32603 with `data.exception_type`. The done callback clears busy state and writes `task.finished` with `result` or `error`.
- Cancellation: `CancellationToken` plus `check_cancelled(token)` (`quicken_helper/utilities/progress.py`, raises `OperationCancelledError`). An operation that never checks the token cannot be interrupted once running.
- Payload validation (`payloads.py`): `ParamReader(params, allowed)` rejects unknown keys and offers `text`, `flag`, `integer`, `fraction`, `text_list`; failures raise -32602 via `invalid_param(param, reason)`. Decimals are serialized as `str(Decimal)` (`serialize_split`, `serialize_transaction`). `payloads.py` is about 490 lines; new readers belong in a new module.
- Handler structure (`handlers_session.py`): read params, check preconditions (-32002 via `SidecarState.require_*`), check output path (`check_output_free` -> -32003 `{"path", "reason": "exists"}`), then `tasks.begin`. `handle_convert` is the closest precedent for `probe.run`.

Contracts (`contracts/sidecar-protocol/v1/`): root `common.schema.json`, `envelope.schema.json`, `errors.schema.json`; `methods/<method>.schema.json` with `$defs` `params`, `result`, `request`, `response`, and for long-running methods `finished_result` and `finished`; `notifications/task.progress.schema.json`, `notifications/task.finished.schema.json`; `examples/<method>.request.json`, `.response.json`, and `.finished.json` for long-running methods, plus `error.<code>.json` and `task.*` examples.

String-encoded decimals: `common.schema.json` `$defs/decimal` is `{"type": "string", "pattern": "^-?[0-9]+(\\.[0-9]+)?$"}`, used by `split.amount` and the transaction `amount` fields. New money fields reference `../common.schema.json#/$defs/decimal`. No exponent form is allowed, so Python must serialize with a fixed-point format (`format(value, "f")`) rather than `str(value)` for values such as `Decimal("1E+2")`.

Tests that enumerate methods, schemas, or examples (each needs an update when methods are added):

| Test location | What it pins |
|---|---|
| `tests/sidecar/sidecar_harness.py` `D3_METHODS` | The sorted list of 16 method names (comment "The 16 D3 request methods") |
| `tests/sidecar/test_sidecar_dispatcher.py` (handshake test) | `result["methods"] == D3_METHODS` |
| `tests/sidecar/test_sidecar_contract.py` `LONG_RUNNING` | Methods that must have `finished_result` |
| `tests/sidecar/test_sidecar_contract.py` `test_contract_completeness` | Every `D3_METHODS` entry has schema and examples; no unexpected example; `len(CONTRACT_ROOT.rglob("*.schema.json")) == 21` |
| `tests/sidecar/test_sidecar_contract.py` `drive_all_methods`, `test_dispatcher_messages_validate` | Sends every method once; asserts `answered == set(D3_METHODS)`; `Session` builds `SidecarServices` with fakes |
| `tests/sidecar/test_sidecar_contract.py` `test_every_example_validates` | Every example validates (self-extending) |
| `contracts/sidecar-protocol/v1/examples/system.handshake.response.json` | Literal 16-name `methods` list (validated against schema only; content not compared) |
| `tests/desktop/contracts/protocol-v1.contract.test.ts` | `methodFixtures` keyed by every `MethodName`; `METHOD_NAMES` equals the `methods/` file stems; allowlist length `METHOD_NAMES.length - 3`; `schemaFiles.length > 18` |
| `tests/desktop/shared/protocol/v1-methods.test.ts` | "METHOD_NAMES lists the sixteen v1 methods" (`expectedCount = 16`) |
| `tests/desktop/shared/ipc/channels.test.ts` | Renderer allowlist `toHaveLength(13)` |
| `desktop/shared/protocol/v1-methods.ts` | `MethodMap` and the compile-checked `methodNameRecord` |

Integration hazard: children 1 to 7 also add methods (E12), so these literal counts conflict at every fan-in. Recommend that this child's new assertions pin its own added set (for example a `GROCERY_AND_PROBE_METHODS` tuple that must be a subset of `D3_METHODS`) and that the two literal counts be updated by whichever child lands last, or replaced by set comparisons; see Open Decision OD-17.

### 1.3 Desktop

- No navigation: `desktop/renderer/app.tsx` renders, inside `<main>`, the heading, `SidecarStatusBanner` (when a status store exists), `<ConvertViewHost />`, and the Merge view inside `MergeApiProvider`. A new view is "registered" by adding its host element to `App`. `tests/desktop/renderer/app.test.tsx` asserts `api.statusListeners.size` is `2` (status store plus Convert adapter); every new view whose adapter subscribes to status raises that count and needs that test updated.
- Convert view (closest precedent for the Probe view), in `desktop/renderer/convert/`:
  - `ConvertViewHost.tsx` builds a `ConvertApi` once over the bridge when `hasQuickenHelperApi(window)`; renders nothing outside the shell.
  - `convertApi.ts` (type-only): the narrow port (`invoke` limited to `"convert.run" | "task.cancel"`, `onNotification`, `selectInputFile`, `selectOutputFile`, `getStatus`, `onStatusChange`).
  - `convertApiAdapter.ts`: the only module that knows the bridge signature; maps `SidecarStatus` to `"starting" | "ready" | "fatal"`, maps notifications, and maps dialogs to `openFile` (first path) and `saveFile`.
  - `ConvertView.tsx`: `useReducer(convertReducer)` from `convertState.ts`, subscribes to notifications and status before any invoke, `startRequest` handles the `{task_id}` result, -32003 `exists` as an overwrite prompt, and transport failures as -32603; `task.cancel` on Cancel; `ProgressPanel` and `LogPane` render state. Form fields are text inputs with Browse buttons (`ConvertForm.tsx`), so paths can be typed.
- Merge views use `useSidecarTask` (`desktop/renderer/merge/useSidecarTask.ts`): subscribe before invoke, buffer notifications until the `task_id` arrives, replay, resolve on `task.finished`, ignore -32005 on cancel. Its `TaskMethod` union is closed to the five Merge methods.
- Bridge (`desktop/preload/create-bridge.ts`, `desktop/shared/ipc/bridge-api.ts`): `window.quickenHelper` has exactly six members: `invoke`, `onNotification`, `onStatus`, `getStatus`, `openFile`, `saveFile`. `invoke` accepts any `RendererMethod`; `RENDERER_METHOD_ALLOWLIST` (`desktop/shared/ipc/channels.ts`) is derived from `METHOD_NAMES` minus `system.*`, so new methods are allowed automatically once added to `MethodMap`.
- Dialogs (`desktop/main/dialog-adapter.ts`, `desktop/main/ports.ts`): `openFile` passes `properties: ["openFile"]` or `["openFile", "multiSelections"]`; `OpenDialogRequest.properties` admits only those two values. There is no directory picker. `saveFile` returns one path or null.
- IPC (`desktop/main/ipc-handlers.ts`): four renderer-to-main channels; `CHANNEL_INVOKE` checks sender, allowlist (-32601), params object (-32602), serving state (-32002), then forwards with `requestTimeoutMs`.
- Notifications: `desktop/main/notification-forwarder.ts` sends each sidecar notification to the renderer on `CHANNEL_NOTIFICATION`; the bridge accepts only `task.progress` and `task.finished`.
- Shared protocol types (`desktop/shared/protocol/v1-methods.ts`): hand-written `MethodMap`, `METHOD_NAMES`, `ErrorCode`, `TaskFinishedParams` (`result` is `Record<string, unknown>`). Decimals are `string` (for example `Split.amount`).
- `jest.config.cjs`: thresholds read from `CLAUDE.md`; a glob key `./desktop/**/*.{ts,tsx}` applies both thresholds to every desktop file, so a new file is covered without an entry; by convention each feature also adds an explicit file list (`convertViewProductionFiles`, `mergeProductionFiles`), and type-only modules are left out of the lists.
- `.dependency-cruiser.cjs` rules: `renderer-only-renderer-and-shared`, `renderer-no-node-builtins`, `preload-allowed-imports`, `main-not-renderer`, `shared-no-other-layers`, `shared-no-node-or-electron`, `electron-value-import-outside-entry`, `no-circular`, `not-to-unresolvable`.

### 1.4 Packaging and dependencies

- `pyproject.toml`: `hypothesis = "^6.170.27"` and `jsonschema` are already dev dependencies. Runtime dependencies are `pandas`, `pyparsing`, `openpyxl`; no HTTP library (use `urllib.request`; Ruff S310 has a pre-authorized pattern for trusted HTTPS endpoints with a timeout).
- No package data exists yet under `quicken_helper/` (no `.json`, `.xml`, `.csv`, or `.txt` files).
- PyInstaller has no committed spec; `package.json` script `package:sidecar` passes CLI flags (`--onedir --console ... --hidden-import openpyxl quicken_helper/sidecar/__main__.py`). PyInstaller does not collect package data files unless told; `--collect-data MODULENAME` collects all data of a package (verified in the PyInstaller usage documentation). Child 2 (E4 default XML) faces the same need; whichever child lands first adds the flag.
- Poetry: with `[project]` metadata and no explicit include list, Poetry builds include tracked files inside the package directory; orchestrator to confirm with `poetry build` if a wheel is relevant (the desktop build uses PyInstaller, not the wheel).
- CI has a `privacy-scan` job (`Privacy scan`, `scripts/privacy/`) that is in the `needs` of the required gate; `CLAUDE.md` `## Trunk and CI` still lists seven checks (documentation drift, not in scope). The scanner flags 9-digit runs (`_ROUTING`) and card-like runs; BLS series IDs such as `APU0000708111` do not match either pattern (letter before the digit run; 10-digit run).

## 2. Candidate Approaches

### 2.1 Probe execution in the sidecar

- Selected: call `run_probe` directly inside a `TaskManager.begin` operation, through a new `SidecarServices.run_probe` field whose default is `qdx_probe.run_probe`. Same function as the CLI, so the report is identical by construction; testable with a fake; no subprocess.
- Rejected: spawning `python -m quicken_helper.legacy.qdx_probe` as a child process (not available in the frozen sidecar without extra packaging, adds process I/O, and the stdout summary would need parsing).

### 2.2 Baseline price source

- Selected: BLS CPI Average Price series (public, keyless v1 API, U.S. city average, food prices excluding sales tax), cached in an E2 table, behind a `BaselinePriceSource` Protocol.
- Rejected for this child: Kroger Products API. Requires developer registration, an application, OAuth2 client credentials, and acceptance of an acceptable-use policy; prices are store-context data (secondary sources show product search tied to a `locationId`); the official documentation pages are a client-rendered application that could not be read during this research, so terms on caching and use are unverified. A store location in settings is also personal data under the Owner Rules. See Automation Feasibility.

### 2.3 Editable list file

- Selected: one JSON file, `quicken_helper/grocery/data/grocery-lists.default.json`, read with `importlib.resources`, copied on first use to the user data directory (E3), validated on load with the previous valid copy kept on an invalid edit (the same pattern as E4).
- Rejected: a Python literal (not a user-editable file), YAML (no YAML parser in dependencies), CSV (cannot hold aliases, mappings, and deposit patterns in one file).

## 3. Behavior Semantics

### 3.1 Probe

- Inputs: QDX path (required), data-model QIF path (optional), output path (optional; `.txt` file or directory).
- Success: `task.finished` `succeeded` with the report text and the CLI's summary facts.
- Failure: missing QDX is rejected before a task starts; read/write `OSError` -> -32003; corrupt ZIP or other exception -> -32603.
- Cancellation: honored only before the probe starts (one `check_cancelled` before `run_probe`); a cancel during the probe is reported as succeeded when the probe completes. Document this; no `run_probe` change.

### 3.2 Grocery analysis

Scope: order items (E6) whose categorizer result (E8) is `Food: Groceries`, analyzed per order and per matched transaction, when the setting is on. No prompt ever blocks; uncertain results carry a review flag.

Per item, in order:

1. Deposit detection: description matches a deposit pattern from the list file (for example `bottle deposit`, `container deposit`, `crv`, `bottle dep`). A deposit inherits the classification of the nearest preceding grocery item of the same order in item sequence. Valuation: necessary-at-baseline equals the price paid with zero premium when inherited necessary; discretionary when inherited discretionary. A deposit with no preceding grocery item is flagged and treated as necessary at price paid (OD-8).
2. Normalization: lowercase, collapse whitespace, strip punctuation except `/` and `.` inside numbers, remove size tokens (section 3.4), remove modifier tokens (`organic`, `natural`, and configured premium-brand tokens) to reach the conventional equivalent, then apply `premium_forms` (for example `chicken nuggets` -> `chicken breast, boneless`) and `baseline_substitutions` (for example `beef burger patties` -> `ground beef 80/20`).
3. Classification precedence: list match (necessary or discretionary aliases, longest alias wins; tag `List`), else LLM judgment (tag `Judgment`) cached by normalized description, merchant, and list version. A user correction rewrites the user-data list file (adds the normalized description as an alias of the chosen entry or list) so later runs tag `List`; the correction is also recorded in the database.
4. Baseline price per unit for necessary items: override table entry for the canonical item, else BLS series mapped in the list file (purchase month; else latest published earlier month), else `estimated` (price paid; zero premium). Discretionary items need no baseline.
5. Unit conversion (section 3.4) and bucket arithmetic (section 3.5).

Ordering rules: deposit inheritance depends on item sequence, so items are processed in stored order; everything else is order-independent.

### 3.3 Invariants

- Per line: `necessary + premium + discretionary == actual` exactly; `0 <= necessary <= actual`; `premium >= 0`; a discretionary line has `necessary == premium == 0`; an estimated line has `premium == 0`.
- Per transaction and per report: bucket sums equal the grocery pre-tax subtotal, defined as the sum of the grocery item line totals (OD-12). The check is computed independently (sum of stored line totals versus sum of stored buckets); a mismatch is stored with status `mismatch` and surfaced in the report and in `task.finished` counts.

### 3.4 Unit conversion

E6 gives quantity, unit price, and line total; the pack size is usually only in the description. Deterministic approach:

1. Parse the first size expression from the original description with a closed unit table. Recognized forms: `<n> <unit>`, `<n><unit>`, multipacks `<k> x <n> <unit>`, `<k> pk <n> <unit>`, `<k>-pack <n> <unit>`, and counts `<n> ct`, `<n> count`, `dozen`, `doz`. Numbers are parsed with `Decimal` (no float).
2. Closed unit table (exact `Decimal` factors): mass `oz` = 1/16 `lb`, `lb`/`lbs` = 1 `lb`, `g` = 1/453.59237 `lb`, `kg` = 1000 g; volume `fl oz` = 1/128 `gal`, `pt` = 1/8 `gal`, `qt` = 1/4 `gal`, `gal` = 1 `gal`, `ml` = 1/3785.411784 `gal`, `l` = 1000 ml; count `ct`/`count`/`each` = 1 `each`, `dozen` = 12 `each`. BLS units map into these: per lb, per doz, per gal, per 1/2 gal, per 16 oz, per 8 oz, per 12 oz, per 2 liters.
3. A bare `oz` is mass unless the canonical item's baseline unit is a volume, in which case it is read as `fl oz` (documented rule, because retail beverage descriptions often write `oz` for fluid ounces).
4. Cross-dimension (mass versus volume) is never converted.
5. Baseline line value = `quantity x pack_size_in_baseline_units x baseline_unit_price`.
6. Fallbacks, in order: no size parsed and the baseline unit is `each` or `dozen` -> per-each using quantity; otherwise -> `estimated` (price paid, zero premium) with a review flag and reason `size_unparsed` or `unit_mismatch`.
7. Fractional quantities (weight-priced produce) without a parsed size are `estimated` with reason `weight_unit_unknown` (OD-10), because E6 does not state the quantity unit.

### 3.5 Bucket arithmetic and rounding

Rule per necessary line (cents quantization with `Decimal.quantize(Decimal("0.01"), ROUND_HALF_EVEN)`):

- `baseline_line = quantize(qty x pack_size x baseline_unit_price)`
- `necessary = min(actual, baseline_line)`
- `premium = actual - necessary`
- `discretionary = 0`

Per discretionary line: `necessary = premium = 0`, `discretionary = actual`.

`premium` computed as `actual - necessary` equals `(actual_unit - baseline_unit) x qty` up to one rounding step when actual exceeds baseline, is zero otherwise, and keeps the exact-sum invariant because every line partitions its own `actual`.

Worked synthetic example (one order; all values invented):

| Item | Class | Actual | Baseline basis | baseline_line | Necessary | Premium | Discretionary |
|---|---|---|---|---|---|---|---|
| A: whole milk 1 gal, qty 2 | necessary (List) | 8.58 | 3.987 per gal x 2 = 7.974 | 7.97 | 7.97 | 0.61 | 0 |
| B: chicken nuggets 24 oz, qty 1 | necessary via premium form of boneless chicken breast | 7.99 | 1.5 lb x 4.10 per lb = 6.150 | 6.15 | 6.15 | 1.84 | 0 |
| C: candy bar, qty 1 | discretionary (List) | 3.49 | none | none | 0 | 0 | 3.49 |
| D: bottle deposit (follows C) | inherits discretionary | 0.60 | none | none | 0 | 0 | 0.60 |
| E: bananas 2.1 lb (size parsed), qty 1 | necessary (List) | 1.16 | 2.1 lb x 0.62 per lb = 1.302 | 1.30 | 1.16 | 0 | 0 |
| Totals | | 21.82 | | | 15.28 | 2.45 | 4.09 |

15.28 + 2.45 + 4.09 = 21.82, equal to the grocery pre-tax subtotal 8.58 + 7.99 + 3.49 + 0.60 + 1.16 = 21.82. Line E shows actual below baseline: necessary is capped at actual and premium is zero.

Rounding hazards identified:

- BLS values carry three decimals (for example `3.987`), and conversion factors such as 1/453.59237 produce long fractions, so `qty x baseline` is rarely a whole number of cents.
- Quantizing the per-unit difference before multiplying breaks the invariant. Synthetic case: qty 3, actual unit 4.29 (actual 12.87), baseline 3.987. `quantize(4.29 - 3.987) x 3 = 0.30 x 3 = 0.90`, while `necessary = quantize(11.961) = 11.96` leaves `12.87 - 11.96 = 0.91`; 11.96 + 0.90 = 12.86, one cent short. Computing premium as `actual - necessary` per line avoids this.
- Division inside conversion (`g` and `ml` factors) must use a `decimal.Context` with sufficient precision (for example 28 digits, the default) and quantize only once, at `baseline_line`.
- Serialization: emit decimals with `format(value, "f")` so the `common.schema.json` decimal pattern (no exponent) holds.

### 3.6 Property-based tests (`hypothesis`, already a dev dependency)

Strategies:

- `actual`: `st.decimals(min_value=Decimal("0.00"), max_value=Decimal("9999.99"), places=2, allow_nan=False, allow_infinity=False)`.
- `baseline_unit_price`: `st.decimals(min_value=Decimal("0.001"), max_value=Decimal("100.000"), places=3)` (BLS precision); a second strategy with `places=6` for converted prices.
- `quantity`: `st.integers(min_value=1, max_value=24)` mapped to `Decimal`; `pack_size`: `st.decimals(min_value=Decimal("0.01"), max_value=Decimal("10"), places=4)`.
- `classification`: `st.sampled_from(["necessary", "discretionary"])`; `estimated`: `st.booleans()`.
- Lines: `st.lists(st.builds(GroceryLine, ...), max_size=40)`.

Properties: per-line partition equality; `necessary <= actual`; `premium >= 0`; `premium == 0` when `actual <= baseline_line`; discretionary and estimated line constraints; report sum equals subtotal; result invariant under permutation of lines that contain no deposits; deposit inheritance equals the classification of the nearest preceding non-deposit line.

## 4. Requirements Mapping

### 4.1 Sidecar methods (additive; `protocol_version` stays `1.0`)

| Method | Kind | Params | Result / finished_result |
|---|---|---|---|
| `probe.run` | long-running | `qdx_path` (string, required), `data_model_path` (string), `out_path` (string) | `task_ref`; finished: `report_text` (string), `report_path` (string or null), `artifacts_dir` (string or null), `artifacts` (array of string) |
| `grocery.analysis.run` | long-running | `date_from`, `date_to` (ISO date strings, optional), `reanalyze` (boolean, default false) | `task_ref`; finished: `status` (`completed` or `disabled`), `items_analyzed`, `transactions_analyzed`, `flagged_count`, `mismatch_count` (integers) |
| `grocery.report.get` | synchronous | `date_from`, `date_to` (optional) | `totals` (`subtotal`, `necessary`, `premium`, `discretionary` as `decimal`), `transactions[]` (key, date, merchant, the four decimals, `status`, `items[]` with description, classification, source tag `List` or `Judgment`, baseline source `override`/`bls`/`estimated`, flags) |
| `grocery.lists.get` | synchronous | none | the working list file content summary (`necessary`, `discretionary` canonical entries with aliases, `version`) |
| `grocery.lists.correct` | synchronous | `description` (string), `classification` (`necessary` or `discretionary`), `canonical` (string, optional) | `version` (new list version), `applied` (boolean) |
| `grocery.overrides.status` | synchronous | none | `path` (string), `present`, `valid` (booleans), `entry_count` (integer), `errors` (array of string) |

`probe.run` handler (`quicken_helper/sidecar/handlers_probe.py`): read params with `ParamReader`; if `not services.path_exists(Path(qdx_path))` raise -32003 with `data = {"path": qdx_path, "reason": "not_found"}` (CLI parity for exit 2, synchronous, no task); then `tasks.begin(operation)` where the operation calls `progress.start(None, label="Probing")`, `check_cancelled(token)`, `services.run_probe(qdx, qif, out)`, `progress.finish()`, and returns the result. `report_path` and `artifacts_dir` follow the CLI's derivation (`.txt` suffix rule). No overwrite check (CLI parity, OD-1).

Grocery handlers (`handlers_grocery.py`, readers and serializers in `payloads_grocery.py`) call a grocery service obtained through a new `SidecarServices` field (a factory, so tests inject a fake and no database or network is touched at import).

Contract files: 6 new method schemas and 14 new example files (request and response for each of 6 methods, finished for the 2 long-running methods). Common money fields reference `$defs/decimal`.

### 4.2 Python package `quicken_helper/grocery/` (E1)

| Module | Kind | Responsibility |
|---|---|---|
| `model.py` | pure | Frozen dataclasses: `GroceryLine`, `LineBuckets`, `TransactionBuckets`, `BaselinePrice`; enums `GroceryClass`, `ClassSource` (`List`, `Judgment`), `BaselineSource` (`override`, `bls`, `estimated`) |
| `ports.py` | Protocols | `GroceryItemSource`, `GroceryJudge`, `BaselinePriceSource`, `GroceryRepository`, `GroceryListStore` (section 4.4) |
| `units.py` | pure | Closed unit table, size parsing, conversion |
| `normalize.py` | pure | Description normalization, modifier stripping, premium-form and substitution mapping, deposit detection |
| `lists.py` | pure | List-file schema validation, matching, correction application, version hash |
| `lists_store.py` | I/O | Default resource read, first-use copy, load-validate-keep-previous, save (injected read/write seams) |
| `overrides.py` | pure plus thin I/O | Override table parse, status, lookup |
| `buckets.py` | pure | Section 3.5 arithmetic and invariant check |
| `baseline.py` | pure | Resolution chain override -> public sources -> estimated |
| `bls.py` | I/O adapter | BLS API client over `urllib.request` with injected opener, timeout, v1 or v2 by key presence |
| `analysis.py` | application | Runs the analysis over the ports with progress and cancellation |
| `repository.py` and its migration | I/O | E2 tables (section 4.5), bound to child 1's storage interface |
| `data/grocery-lists.default.json` | data | Editable default lists |

Upstream bindings (children 1, 3, 5 are not on this branch; their only contract is the epic manifest): `GroceryItemSource` (E6 items and E8 category results), `GroceryJudge` (E8 client wrapper and request builder), `GroceryRepository` and migrations (E2), settings and credentials (E3) are each bound by one adapter module written at execution time against the upstream symbols present then. No upstream symbol name is asserted here.

### 4.3 List file format (schema version 1, synthetic content)

```json
{
  "schema_version": 1,
  "necessary": [
    {"canonical": "milk, whole, gallon", "aliases": ["whole milk", "milk vitamin d"],
     "baseline": {"bls_item": "709112", "unit": "gal"}},
    {"canonical": "chicken breast, boneless", "aliases": ["chicken breast"],
     "baseline": {"bls_item": "FF1101", "unit": "lb"}},
    {"canonical": "ground beef 80/20", "aliases": ["ground beef"],
     "baseline": {"bls_item": "703112", "unit": "lb"}}
  ],
  "discretionary": [
    {"canonical": "candy", "aliases": ["candy bar", "chocolate bar"]}
  ],
  "modifiers": ["organic", "natural"],
  "premium_brands": [],
  "premium_forms": [{"match": "chicken nuggets", "maps_to": "chicken breast, boneless"}],
  "baseline_substitutions": [{"match": "beef burger patties", "maps_to": "ground beef 80/20"}],
  "deposit_patterns": ["bottle deposit", "container deposit", "bottle dep", "crv"]
}
```

`premium_brands` ships empty in the repository (brand names are not needed for synthetic defaults); the user adds tokens in the user-data copy. A correction appends to `aliases` of the chosen entry, or creates an entry in the chosen list when `canonical` is absent.

Override table (user data directory, JSON, schema version 1): `{"schema_version": 1, "entries": [{"canonical": "...", "unit": "lb", "price": "4.10", "note": "..."}]}`; `price` is a decimal string. Tests use synthetic tables only.

### 4.4 Protocols (narrow seams)

```python
class GroceryJudge(Protocol):
    def judge(self, requests: Sequence[JudgmentRequest]) -> Sequence[JudgmentResult]: ...
# JudgmentRequest: description: str, merchant: str  (nothing else; Owner Rule)
# JudgmentResult: classification: GroceryClass, generic_name: str | None,
#                 low_confidence: bool

class BaselinePriceSource(Protocol):
    name: BaselineSource
    def lookup(self, item: CanonicalItem, purchase_date: date) -> BaselinePrice | None: ...

class GroceryItemSource(Protocol):
    def grocery_items(self, date_from: date | None, date_to: date | None) -> Sequence[GroceryOrderItems]: ...
```

The `GroceryJudge` adapter builds a classification request with child 5's request builder (system text stating the necessary/discretionary question and asking for a generic item name), sends it through child 5's client wrapper so token usage and cost are recorded under E8, and caches by normalized description, merchant, and list version. The LLM never receives list entries, prices, quantities, dates, or order identifiers; the returned `generic_name` is mapped to a canonical entry deterministically by `lists.py`.

### 4.5 Settings (E3) and storage (E2)

Settings keys (typed accessors, defaults):

- `grocery.analysis_enabled`: bool, default `true`.
- `grocery.lists_path`: path, default `<user data dir>/grocery/grocery-lists.json`.
- `grocery.overrides_path`: path, default `<user data dir>/grocery/baseline-overrides.json`.
- `grocery.price_sources.bls.enabled`: bool, default `true`.
- `grocery.price_sources.bls.area_code`: string, default `"0000"` (U.S. city average; regional codes are allowed values).
- `grocery.price_cache_refresh_days`: int, default `7` (minimum age before a cached period is re-requested; published months are immutable except for revisions).

Credential store (E3) key: `bls-api-key` (optional; selects API v2 when present).

E2 migration tables owned by `grocery/`:

- `grocery_item_analysis`: order key (retailer, order identifier), item sequence, normalized description, canonical item, classification, class source, is_deposit, baseline unit price (NUMERIC/decimal text), baseline unit, baseline source, baseline period, quantity, pack size, pack unit, actual, necessary, premium, discretionary (NUMERIC), flags (text), list version, analyzed_at. Upsert key: order key plus item sequence.
- `grocery_transaction_summary`: transaction key from the matcher (E6), order key, subtotal, necessary, premium, discretionary, status (`ok` or `mismatch`), analyzed_at.
- `grocery_price_cache`: source, series_id, area_code, year, period, value (NUMERIC), unit, fetched_at; primary key (source, series_id, year, period).
- `grocery_judgment_cache`: normalized description, merchant, list version, classification, generic name, low_confidence, created_at.
- `grocery_corrections`: normalized description, classification, canonical, corrected_at.

### 4.6 Desktop (E14)

- `desktop/renderer/probe/`: `ProbeViewHost.tsx`, `probeApi.ts` (type-only port: `invoke("probe.run" | "task.cancel")`, notifications, `selectQdxFile`, `selectDataModelFile`, `selectReportFile`, status), `probeApiAdapter.ts`, `probeState.ts` (reducer), `probeParams.ts` (validation and params), `ProbeView.tsx`. Three text fields with Browse buttons (QDX via `openFile` filter `qdx`, QIF via `openFile` filter `qif`, report via `saveFile` filter `txt`); a directory output is typed into the field (no bridge change, OD-2). Result area: the report text in a `<pre>` block, then the CLI summary lines (`Wrote report: ...`, `Artifacts dir: ...`, `Saved N artifact(s).`) when an output path was given.
- `desktop/renderer/grocery/`: report view (totals, per-transaction rows expandable to items with source tags and flags), per-item classification correction, override-table status panel; triggers `grocery.analysis.run` on open (OD-14).
- `desktop/shared/protocol/v1-methods.ts`: six `MethodMap` entries and `methodNameRecord` keys; decimals typed `string`.
- `app.tsx`: add both hosts; update `tests/desktop/renderer/app.test.tsx` listener count.
- `jest.config.cjs`: add `probeViewProductionFiles` and `groceryViewProductionFiles` lists, excluding type-only port files.
- Packaging: add `--collect-data quicken_helper` (or `--collect-data quicken_helper.grocery`) to `package:sidecar` in `package.json`.

## Numeric Derivation Evidence

### N1: current number of v1 request methods (16)

- Complete Family: every request method the sidecar serves on this branch.
- Exhaustive Search Scope: `contracts/sidecar-protocol/v1/methods/` and `quicken_helper/sidecar/` handler tables.
- Inclusion Rules: a method schema file or a key of a handler table merged into `Dispatcher._handlers`.
- Exclusion Rules: notifications (`task.progress`, `task.finished`) and root schemas.
- Primary Search Strategy or Query Expression: Glob of `contracts/sidecar-protocol/v1/methods/*.schema.json`.
- Primary Member Set: convert.run; match.categories.list, pair, run, unpair; match.transactions.list, pair, run, unpair; session.load_excel, load_qif, save; system.handshake, ping, shutdown; task.cancel.
- Primary Count: 16.
- Cross-check Search Strategy or Query Expression: reading `Dispatcher.__init__` (4 control keys) plus `SESSION_HANDLERS` (Read of `handlers_session.py`) plus `MATCH_HANDLERS` (Read of `handlers_match.py`).
- Cross-check Member Set: system.handshake, system.ping, system.shutdown, task.cancel; session.load_qif, session.load_excel, session.save, convert.run; match.transactions.run, list, pair, unpair; match.categories.run, list, pair, unpair.
- Cross-check Count: 16.
- Member-set Comparison: normalized sets are identical (16 = 16, no member in one set only). The handshake example's literal list also holds the same 16 names.

### N2: current number of v1 schema files (21)

- Complete Family: every `*.schema.json` under `contracts/sidecar-protocol/v1/`.
- Exhaustive Search Scope: the contract root recursively.
- Inclusion Rules: file name ends `.schema.json`.
- Exclusion Rules: example files.
- Primary Search Strategy or Query Expression: Glob of `contracts/**` filtered to `.schema.json`.
- Primary Member Set: common, envelope, errors (3 root); 16 method schemas (N1); task.finished, task.progress (2 notifications).
- Primary Count: 21.
- Cross-check Search Strategy or Query Expression: the assertion `len(list(CONTRACT_ROOT.rglob("*.schema.json"))) == 21` in `tests/sidecar/test_sidecar_contract.py`, read directly, plus the arithmetic of the three folder listings.
- Cross-check Member Set: root 3 + methods 16 + notifications 2.
- Cross-check Count: 21.
- Member-set Comparison: identical.

### N3: methods and contract files added by this child (6 methods, 6 schemas, 14 examples)

- Complete Family: the methods proposed in section 4.1.
- Exhaustive Search Scope: the four bullets of issue `## Proposed Behavior` item 4 ("probe run (task), grocery analysis run and report, list edit, override-table status") mapped to methods.
- Inclusion Rules: one method per distinct operation; "list edit" split into read and correct.
- Exclusion Rules: none.
- Primary Search Strategy or Query Expression: enumeration of section 4.1 table rows.
- Primary Member Set: probe.run, grocery.analysis.run, grocery.report.get, grocery.lists.get, grocery.lists.correct, grocery.overrides.status.
- Primary Count: 6 methods; long-running 2 (probe.run, grocery.analysis.run).
- Cross-check Search Strategy or Query Expression: per-issue-bullet derivation (probe run -> 1; analysis run and report -> 2; list edit -> 2; override status -> 1).
- Cross-check Member Set: same six names.
- Cross-check Count: 6; examples = 6 x 2 + 2 = 14.
- Member-set Comparison: identical. After this child alone, totals would be 22 methods and 27 schemas; because children 1 to 7 also add methods, absolute totals are not proposed as acceptance criteria (OD-17).

## 6. Testing Implications

- Python unit tests mirror the package: `tests/grocery/test_units.py`, `test_normalize.py`, `test_lists.py`, `test_lists_store.py` (in-memory read/write seams), `test_overrides.py`, `test_buckets.py`, `test_buckets_properties.py` (hypothesis), `test_baseline.py`, `test_bls.py` (injected opener with canned JSON; v1 and v2 payloads; HTTP error, malformed JSON, missing period), `test_analysis.py` (fake ports, progress and cancellation), `test_repository.py` (in-memory SQLite per E2).
- Sidecar: `tests/sidecar/test_sidecar_handlers_probe.py` (missing QDX -32003, param errors -32602, result mapping for the three output forms, cancellation before start), `test_sidecar_handlers_grocery.py`, a differential test `test_sidecar_probe_parity.py` (sidecar `probe.run` report text equals `run_probe` text for the same synthetic bytes through the `read_bytes` seam, with a negative control), and updates to `sidecar_harness.D3_METHODS`, `test_sidecar_contract.py` (`LONG_RUNNING`, `drive_all_methods`, the schema count, `Session` fakes).
- CLI unchanged: the existing `tests/legacy/test_qdx_probe*.py` stay unchanged and must pass.
- TypeScript: `tests/desktop/renderer/probe/*.test.ts(x)`, `tests/desktop/renderer/grocery/*.test.ts(x)`, updates to `protocol-v1.contract.test.ts` (`methodFixtures`), `v1-methods.test.ts`, `channels.test.ts`, `app.test.tsx`.
- No temporary files, no network, no real waits: list and override I/O through seams; BLS through an injected opener; clock injected for `fetched_at` and period selection.

## Pre-Mortem

- Review checklists: a reviewer can flag float use in money paths, `str(Decimal)` exponent output against the `decimal` pattern, broad `except` in the BLS adapter, an S310 suppression without the pre-authorized comment, or any LLM payload field beyond description and merchant. Mitigation: the plan carries a task that greps the grocery package for `float(` and for the request-builder call site, uses the exact S310 comment format, and adds a test asserting the exact judgment request fields.
- Coverage: per-file 85% line and 75% branch apply to every new Python and TypeScript file; thin I/O adapters (`bls.py`, `lists_store.py`, `repository.py`, upstream binding adapters) and React hosts are the likely misses. Mitigation: injected seams for every I/O call, one test file per production file, and a per-file coverage read from `artifacts/python/coverage.json` and `artifacts/typescript/coverage/coverage-summary.json` before final QA.
- Mirror parity: the two contract sides must agree (Python schemas and dispatcher versus `v1-methods.ts` and the TS contract test); the literal counts in `D3_METHODS`, `v1-methods.test.ts` (16), `channels.test.ts` (13), and the schema count (21) diverge at each epic fan-in. Mitigation: one task updates both sides in the same commit and replaces literal counts with set assertions or records the expected merge conflict for the integration branch. No harness mirror under `extensions/` is touched.
- File size: `quicken_helper/sidecar/payloads.py` is about 490 lines and `handlers_session.py` about 290; adding grocery readers there approaches the 500-line guidance. Mitigation: new modules `handlers_probe.py`, `handlers_grocery.py`, `payloads_grocery.py`; grocery package modules kept under 500 lines each.
- Test isolation: list-file copy, override reads, the BLS cache, and the judgment cache all touch disk or network in production. Mitigation: every boundary is a constructor-injected callable or Protocol; repository tests use in-memory SQLite; no test reads the user data directory or `artifacts/`.
- CI-only behavior: Python tests run on a Windows runner, so `report_path` built with `Path` uses backslashes there; tests must compare against `str(Path(...))` as `test_main_runs_probe_and_prints_summary` already does. The packaging smoke job builds the frozen sidecar, and a missing `--collect-data` flag makes the default list unreadable only at run time. Mitigation: a unit test of the resource loader plus an optional packaging-smoke check that the data file exists in the unpacked sidecar.
- Evidence: the BLS facts (limits, units, series IDs) come from fetched public pages and the Kroger facts from secondary sources only. Mitigation: the spec cites the Sources section, records Kroger as excluded, and stores all evidence under `.dev/active/0070-probe-view-grocery-baseline/evidence/<kind>/`.

## Automation Feasibility

| Item | Human interaction needed | Recommendation |
|---|---|---|
| BLS API v1 (no key) | None | Use as the default public source |
| BLS API v2 key | Owner registers an email at BLS and renews yearly | exception: optional; v1 suffices (25 queries per day, 25 series per query); the key, if added later, goes into the credential store |
| Kroger Products API | Developer account, application registration, client secret, acceptable-use acceptance; store location for prices | scope_change: exclude from child 8; record a potential entry for a later evaluation |
| Default list content (what counts as necessary) | Owner judgment is subjective | exception: ship a synthetic default; the owner edits the user-data copy; not blocking |
| LLM judgment | API key (child 5) | none for tests (fakes); production uses child 5's key handling |
| Probe parity on real QDX files | Real files are personal data | none: synthetic byte fixtures only; the owner may run the view locally |

No item requires a halt.

## Recommendations

1. Probe: call `run_probe` through a new `SidecarServices.run_probe` field from a `probe.run` task; synchronous -32003 `not_found` for a missing QDX; no change to `qdx_probe.py`; no overwrite check (CLI parity).
2. Probe view: follow the Convert view structure under `desktop/renderer/probe/`; use the existing `openFile` and `saveFile` bridge members; typed directory output; display report text plus CLI summary lines.
3. Grocery package: pure modules for units, normalization, lists, buckets, baseline; Protocol seams for item source, judge, price sources, repository; adapters bind to children 1, 3, 5 at execution time.
4. Lists: one JSON default under `quicken_helper/grocery/data/`, copied to the user data directory, validated with the previous valid copy kept; add `--collect-data` to `package:sidecar`.
5. Price sources: override table, then BLS Average Price (U.S. city average `0000` by default; purchase month, else the latest earlier published month; values cached in `grocery_price_cache`; v1 without a key, v2 when `bls-api-key` exists), then `estimated`. Exclude Kroger.
6. BLS series to seed the default list (all per the units BLS publishes): eggs grade A large `APU0000708111` (per doz), whole milk `APU0000709112` (per gal), white bread `APU0000702111` (per lb), boneless chicken breast `APU0000FF1101` (per lb), ground beef 100% beef `APU0000703112` (per lb), bananas `APU0000711211` (per lb), potatoes `APU0000712112` (per lb), rice uncooked `APU0000701312` (per lb), flour `APU0000701111` (per lb), sugar `APU0000715211` (per lb), butter `APU0000FS1101` (per lb), cheddar `APU0000710212` (per lb), coffee ground `APU0000717311` (per lb), tomatoes `APU0000712311` (per lb), apples `APU0000711111` (per lb). BLS warns that average prices come from a sample optimized for indexes; the report labels baselines with source and period.
7. Arithmetic: quantize once at `baseline_line` (ROUND_HALF_EVEN, cents); `premium = actual - necessary`; serialize decimals with `format(value, "f")`.
8. LLM: send only description and merchant through child 5's wrapper and builder; receive classification, generic name, and confidence flag; map deterministically.
9. Contract: six additive methods with schemas, 14 examples, and both-side tests; replace literal method counts with set assertions where this child touches them.

## Open Decisions for the Spec

- OD-1 Probe output overwrite: CLI overwrites silently. Recommended: keep parity (no -32003 `exists` check).
- OD-2 Directory output: no directory dialog exists. Recommended: typed directory path plus `.txt` save dialog; no bridge change (adding `openDirectory` would change the six-member D7 bridge and `OpenDialogRequest`).
- OD-3 Probe view output: Recommended: always show the report text; also show the CLI summary lines when an output path was given.
- OD-4 Probe cancellation: Recommended: cancel honored only before the probe starts; documented; no `run_probe` change.
- OD-5 Kroger: Recommended: exclude (scope_change) and record a potential entry.
- OD-6 BLS API version and refresh: Recommended: v1 default, v2 with a stored key; re-request a cached period after `grocery.price_cache_refresh_days`; network failure falls back to cache, then `estimated`, never a prompt.
- OD-7 Ground beef 80/20 mapping: BLS has no 80/20 series. Recommended: `APU0000703112` (ground beef, 100% beef), overridable through the override table; alternatives `703111` (ground chuck) or `FC1101` (all uncooked ground beef).
- OD-8 Deposits: Recommended: inherit the preceding grocery item's class; necessary deposits at price paid with zero premium; a deposit with no preceding grocery item is flagged and treated as necessary at price paid.
- OD-9 Unparseable size: Recommended: `estimated` with a review flag and a reason code.
- OD-10 Weight-priced items with fractional quantity and no parsed size: Recommended: `estimated` with reason `weight_unit_unknown` until E6 carries a quantity unit.
- OD-11 Rounding: Recommended: ROUND_HALF_EVEN at `baseline_line` only; per-line partition.
- OD-12 Grocery pre-tax subtotal: Recommended: sum of grocery item line totals (net of item-level discounts when E6 provides them); order-level discounts and fees are not allocated to buckets.
- OD-13 Returned items: Recommended: excluded from the analysis; refunds are not analyzed.
- OD-14 Trigger: Recommended: the desktop starts `grocery.analysis.run` when the grocery report view opens and after a categorization task finishes; incremental and idempotent; returns `status: "disabled"` when the setting is off.
- OD-15 LLM payload: Recommended: description and merchant only (no list names); generic name returned and mapped locally.
- OD-16 Correction storage: Recommended: rewrite the user-data list file and record a `grocery_corrections` row; later runs tag `List`.
- OD-17 Method-count assertions across the epic: Recommended: pin this child's six methods as a set and update the literal counts (16, 13, 21) in the same change, noting the expected conflict at fan-in.
- OD-18 Override table format: Recommended: JSON with decimal strings, schema version 1, in the user data directory.

## Sources

- https://www.bls.gov/developers/api_faqs.htm (v1 versus v2 limits; registration required for v2)
- https://www.bls.gov/developers/termsOfService.htm (attribution and access limits; no caching clause)
- https://www.bls.gov/developers/api_signature_v2.htm (endpoints, payload, response; `value` shown as a string)
- https://www.bls.gov/cpi/factsheets/average-prices.htm (method, units, geography, food prices exclude sales tax, caveats)
- https://download.bls.gov/pub/time.series/ap/ap.item (item codes and units)
- https://www.bls.gov/help/hlpforma.htm (AP series ID layout: `AP`, `U`, 4-digit area, 6-character item)
- https://pyinstaller.org/en/stable/usage.html (`--add-data`, `--collect-data`)
- https://developer.kroger.com/documentation/public/getting-started/quick-start, https://developer.kroger.com/api-products/api/product-api-public, https://developer.kroger.com/reference/, https://developer.kroger.com/terms (fetched; client-rendered, returned no content)
- https://raw.githubusercontent.com/CupOfOwls/kroger-api/main/README.md and https://raw.githubusercontent.com/CupOfOwls/kroger-mcp/main/README.md (unofficial secondary sources: client credentials for product data, scope `product.compact`, Products limit 10,000 calls per day, product search with a location id, acceptable-use policy link)
- https://pypi.org/project/kroger-api/ (fetched; no content)
