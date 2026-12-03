# target-walmart-sync-receipts — Research

- Issue: #69 (child 7 of epic #62, all-in-one-helper)
- Feature folder: `.dev/active/0069-target-walmart-sync-receipts/`
- Branch researched: the agent worktree branch at commit `97964a1` (children 1 and 3 are not on this branch)
- Timestamp note: the stamp in this file name is NOT a clock reading. The researcher tool set has no clock. The stamp was chosen after the newest clock-read stamp in the feature folder (`evidence/baseline/test-cadence-tier.2026-12-03T17-10.md`). The orchestrator renames the file if an exact UTC write time is required.

## Method and Evidence Limits

- Repository facts were read from the files cited in each section.
- Electron facts marked "docs" were read from the public Electron documentation pages for `session`, `Debugger`, `WebRequest`, `webContents`, and the security tutorial. Facts marked "general knowledge" were not confirmed by a tool call and must be confirmed at plan or execution time.
- PDF library facts marked "PyPI" were read from the public PyPI JSON metadata of each package.
- No retailer page was fetched, no account was used, and no retailer response was observed. Everything stated about retailer data shapes is general knowledge at the level of field categories and is unverified. This is a binding limit of the research, not an omission (see `## Automation Feasibility` and risk R1).
- `Glob` was the search tool for file-existence claims; one `Glob` call with a character-class pattern failed with a tool error and was repeated with a brace pattern.

## 1. Current State: Desktop Architecture and Sidecar Protocol

### 1.1 Layers (epic gui-modernization D6)

| Layer | Files read | Role |
|---|---|---|
| `desktop/shared` | `ipc/channels.ts`, `ipc/bridge-api.ts`, `protocol/v1-methods.ts`, `protocol/json-rpc.ts`, `clock.ts` | Protocol types, channel names, allowlist, pure guards. No Node or Electron import. |
| `desktop/main` | `index.ts`, `window-options.ts`, `ipc-handlers.ts`, `ports.ts`, `sidecar-lifecycle.ts`, `json-rpc-client.ts`, `ndjson-framer.ts`, `notification-forwarder.ts`, `sidecar-command.ts`, `python-command.ts`, `dialog-adapter.ts`, `lifecycle-status.ts`, `console-logger.ts`, `system-clock.ts`, `system-timers.ts` | Electron main process. `index.ts` is thin wiring; every other module depends on the type-only ports in `ports.ts`. |
| `desktop/preload` | `create-bridge.ts`, `index.ts` | `createBridge(ipc)` builds `window.quickenHelper`. |
| `desktop/renderer` | `app.tsx`, `api/`, `components/`, `convert/`, `merge/` | React application. No `orders/` folder exists on this branch. |

`.dependency-cruiser.cjs` enforces the layer rules. Two rules shape this feature:

- `electron-value-import-outside-entry`: only `desktop/main/index.ts` and `desktop/preload/index.ts` may import Electron values. Every other module uses `import type` or a port. `session.fromPartition`, `new BrowserWindow`, and `webContents.debugger` access must therefore be created in `desktop/main/index.ts` and passed to logic modules as ports.
- `renderer-only-renderer-and-shared` and `renderer-no-node-builtins`: renderer panels import only renderer and shared modules. The sync state type must live in `desktop/shared` for both main and renderer to use it.

### 1.2 Security settings and where they are enforced

| Setting | Enforced in | Tested in |
|---|---|---|
| `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, `webSecurity: true`, preload path | `buildWindowOptions` in `desktop/main/window-options.ts` | `tests/desktop/main/window-options.test.ts`, `tests/desktop/main/index.test.ts` |
| CSP (`default-src 'self'` and eight further directives) | `buildContentSecurityPolicy` in `desktop/main/window-options.ts` and the meta tag of `desktop/renderer/index.html` (the page is loaded with `loadFile`, so no header applies; 0046 spec decision 3) | `tests/desktop/main/window-options.test.ts` |
| Navigation limited to the loaded `index.html` | `createNavigationGuard`, `isAllowedNavigation` | same |
| New windows denied | `denyWindowOpen` passed to `setWindowOpenHandler` in `desktop/main/index.ts` | same, and `index.test.ts` |
| IPC sender check | `isTrustedSender` (main window `webContents` and frame URL equal to the `index.html` file URL), called first in every handler of `registerIpcHandlers` in `desktop/main/ipc-handlers.ts` | `tests/desktop/main/ipc-handlers.test.ts`, `ipc-handlers.dialogs.test.ts` |
| Channel allowlist | Exactly four renderer-to-main handlers are registered (`CHANNEL_INVOKE`, `CHANNEL_GET_STATUS`, `CHANNEL_OPEN_FILE`, `CHANNEL_SAVE_FILE`); two main-to-renderer channels (`CHANNEL_NOTIFICATION`, `CHANNEL_STATUS`) in `desktop/shared/ipc/channels.ts` | `tests/desktop/shared/ipc/channels.test.ts`, `ipc-handlers.test.ts` |
| Method allowlist | `RENDERER_METHOD_ALLOWLIST` = every `METHOD_NAMES` entry that does not start with `system.`; `isAllowedMethod` gate in `CHANNEL_INVOKE` (-32601) | `channels.test.ts`, `tests/desktop/contracts/protocol-v1.contract.test.ts` |
| Bridge surface | `createBridge` exposes exactly six members; payload shape guards drop malformed values | `tests/desktop/preload/create-bridge.test.ts`, `tests/desktop/preload/index.test.ts` |

Consequence for this feature: the current allowlist rule cannot express a method that only the main process may call. Payload submission and credential reads must not be callable by the renderer, so the rule in `channels.ts` needs a main-only set (section 5.2).

### 1.3 Sidecar start and transport

- `desktop/main/index.ts` (`onReady`) builds `SidecarLifecycle` with `resolveLaunchCommand` (`resolveSidecarCommand`, `resolveInterpreter`), `spawn`, `systemTimers`, and the logger, then calls `sidecar.start()`.
- `SidecarLifecycle` (`desktop/main/sidecar-lifecycle.ts`) owns one `JsonRpcClient`, frames standard output with `NdjsonFramer`, sends `system.handshake` (`PROTOCOL_VERSION` `1.0`, `CLIENT_NAME`), pings, restarts at most three times, and stops with a kill timeout. Defaults are in `DEFAULT_LIFECYCLE_CONFIG` (`requestTimeoutMs` 30000).
- `JsonRpcClient.request(method, params, { timeoutMs })` resolves to an `InvokeOutcome` and never rejects. The main process can call it directly; the allowlist applies only to `CHANNEL_INVOKE`.
- Line limits: `NdjsonFramer` discards a sidecar-to-shell line longer than `DEFAULT_MAX_LINE_LENGTH` (16 MiB of characters). `MessageReader` in `quicken_helper/sidecar/framing.py` reads shell-to-sidecar lines with `readline()` and has no length limit.

### 1.4 Python sidecar organization

- `quicken_helper/sidecar/__main__.py` (`main`, `serve`) wires streams, `SidecarServices`, `TaskRunner`, `TaskManager`, `HandlerContext`, and `Dispatcher`.
- `quicken_helper/sidecar/dispatcher.py`: `Dispatcher._handlers` merges the four control methods with `SESSION_HANDLERS` and `MATCH_HANDLERS`. `method_names` (sorted keys) is the handshake `methods` list, so a new handler table entry extends the handshake automatically. `CONTROL_METHODS` are exempt from the busy gate; every other method returns -32007 while a task is registered.
- `quicken_helper/sidecar/tasks.py`: a long-running handler returns `context.tasks.begin(operation)`; the operation has the signature `(ProgressReporter, CancellationToken) -> JsonObject`, and its return value is the `task.finished` result. `error_for_exception` maps an `RpcError` unchanged, so an adapter failure raised as `RpcError(INPUT_PARSE_ERROR, data=...)` reaches the client as -32004. One task at a time.
- `quicken_helper/sidecar/context.py`: `SidecarServices` is a frozen dataclass of injected callables with production defaults; `SidecarState` holds session state; `Handler` is `Callable[[HandlerContext, JsonObject], JsonObject | DeferredStart]`.
- `quicken_helper/sidecar/payloads.py`: `ParamReader` and one `read_*` function per method; every violation is -32602 with `data = {"param", "reason"}`.
- No `quicken_helper/orders/`, `storage/`, `settings/`, or `credentials/` package exists on this branch.

### 1.5 Contract tree and contract tests

- `contracts/sidecar-protocol/v1/`: `common.schema.json`, `envelope.schema.json`, `errors.schema.json`, `methods/<method>.schema.json` (16 files), `notifications/` (2 files), `examples/`.
- A method schema holds `$defs` `params`, `result`, `request`, `response`, and, for a long-running method, `finished_result` and `finished` (`methods/session.load_qif.schema.json` is the model). `$id` is `https://quicken-helper.invalid/contracts/sidecar-protocol/v1/methods/<method>.schema.json`.
- Example naming: `<method>.request.json`, `<method>.response.json`, and `<method>.finished.json` for a long-running method.
- Python side, `tests/sidecar/test_sidecar_contract.py`: `test_every_example_validates`; `test_contract_completeness` (iterates `D3_METHODS` and the tuple `LONG_RUNNING`, requires the exact example set, and asserts a literal total of schema files); `test_dispatcher_messages_validate` (`drive_all_methods` must send every method; `answered == set(D3_METHODS)`); `test_each_d4_error_response_validates`. `D3_METHODS` is a literal list in `tests/sidecar/sidecar_harness.py`, also asserted by `tests/sidecar/test_sidecar_dispatcher.py` against the handshake result.
- TypeScript side, `tests/desktop/contracts/protocol-v1.contract.test.ts`: every schema compiles in Ajv strict mode; every example validates; `methodFixtures` holds one typed fixture per `MethodName` (a missing key is a compile error); `METHOD_NAMES` equals the method schema file names; the renderer allowlist equals `METHOD_NAMES` minus `system.*` and has length `METHOD_NAMES.length - 3`.
- Literal counts that change when a method is added: `tests/sidecar/test_sidecar_contract.py` (schema file total), `tests/desktop/shared/protocol/v1-methods.test.ts` (`expectedCount`), `tests/desktop/shared/ipc/channels.test.ts` (allowlist length), and the `D3_METHODS` list. Children 3, 4, 5, 6, and 8 edit the same literals and the same files (`v1-methods.ts`, `sidecar_harness.py`, the two contract tests). See `## Numeric Derivation Evidence` and risk R4.

### 1.6 Packaging

`package.json` script `package:sidecar` runs PyInstaller with CLI arguments and one `--hidden-import openpyxl`; no spec file is committed (0050 spec DPK-10). The CI job `Desktop packaging smoke` installs `poetry install --only main,packaging`, so a PDF library must be a main dependency under `[tool.poetry.dependencies]` in `pyproject.toml`, and any hidden import it needs is added to the `package:sidecar` argument list.

## 2. Session Capture Design

### 2.1 Common frame (both approaches)

- One session per retailer: `session.fromPartition("persist:retailer-target")` and `session.fromPartition("persist:retailer-walmart")`. Docs: a partition that starts with `persist:` is a persistent session; without the prefix it is in-memory.
- One `BrowserWindow` per retailer, created in `desktop/main/index.ts` with options from a new pure builder (no `preload` key, `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, `webSecurity: true`, `show: false`, `session` set to the retailer partition).
- Per retailer session: a permission request handler and a permission check handler that deny everything (docs: Electron approves all permission requests by default; security checklist item 5).
- `setWindowOpenHandler` returns deny. A `will-navigate` guard allows only `https:` URLs whose host is in the retailer profile's host allowlist, parsed with the WHATWG `URL` class (security checklist item 13).
- The retailer `webContents` is never the trusted IPC sender: `isTrustedSender` already requires the main window `webContents`, and a window without a preload has no `ipcRenderer`.
- Retailer content never reaches the renderer: capture bodies travel main process to sidecar only; the status sent to the renderer holds an enumerated state, a retailer identifier, counts, and reason codes.

### 2.2 Approach (a): observe the page's own responses

Mechanism (docs unless marked):

- `webRequest` events expose URL, method, status, and headers; no event exposes the response body. `webRequest` alone cannot capture payloads.
- `webContents.debugger` is a transport for the Chrome DevTools Protocol: `attach(protocolVersion)`, `sendCommand(method, params)`, a `message` event per protocol event, and a `detach` event. The session ends when the `webContents` closes or DevTools is opened for it.
- General knowledge (confirm at plan time against the Chrome DevTools Protocol reference): after `Network.enable`, the events `Network.responseReceived` (URL, status, MIME type, request id) and `Network.loadingFinished` arrive, and `Network.getResponseBody` returns the body for a request id.

Flow: the main process loads the retailer's order-history page URL from the retailer profile; the page issues its own requests with its own headers; the capture filter accepts a response only when its host and path match a capture rule of the profile, its status is 200, and its MIME type is JSON (or HTML for a document rule); the body is read after `loadingFinished`.

- Advantages: no request is composed by the application, so no header, token, or query replication; behavior matches the E10 wording ("captures the retailer's order-history responses inside the user's own logged-in session"); a login page or challenge appears in the same window with no extra logic.
- Limitations: the page must be driven to load each list page and each order detail. Driving is limited to `loadURL` of profile URL templates; clicking, scrolling, and typing are not used. The debugger sees every response of the tab, so the filter is an allowlist and bodies outside it are never read. Opening DevTools detaches the debugger (handled as an error state).

### 2.3 Approach (b): in-session requests to the same endpoints

Mechanism: `ses.fetch(input, init)` sends a request through Chromium's network stack (docs). General knowledge: the request uses the session's cookie store. The docs page read does not state the cookie behavior.

- Advantages: deterministic pagination, no window while logged in, simple fakes.
- Limitations: the application must reproduce the endpoint URLs, query parameters, and any headers or tokens the page script adds. None of these can be observed by an agent (R1), they change without notice, and composed requests are more likely to be answered with a challenge than the page's own requests. A wrong guess fails at run time on the owner's account.

### 2.4 Recommendation

Use approach (a): passive capture through `webContents.debugger` with an allowlist filter, with main-process navigation limited to profile URL templates.

Rejected alternatives:

- (b) `ses.fetch` or `net.request`: requires replicating undocumented request details that cannot be verified without a real session; higher challenge risk.
- `webRequest` only: cannot read bodies.
- Reading page state with `executeJavaScript`: executes application code in a third-party page for data extraction; kept out of the capture path. It may be reconsidered only if a retailer embeds order data in the HTML document and the document capture rule of approach (a) proves insufficient.

### 2.5 Retailer profile and what is publicly known

A retailer profile is one data module per retailer in `desktop/main/retailers/` holding: partition name, host allowlist, order-history start URL, URL templates for further pages, capture rules (`id`, host, path pattern, body kind `json` or `html`), login path patterns, and challenge path patterns.

General knowledge, unverified, field-category level only:

- Target: the order-history pages are a single-page application that loads JSON from an API host; a list response carries order summaries and a detail response carries order lines.
- Walmart: the site is server-rendered with a JSON page-state block embedded in the HTML document and JSON responses for client-side navigation.
- Field categories expected for either retailer: order identifier; order placement date; order-level amounts (subtotal, tax, shipping or delivery, fees, discounts, total); line items (description, quantity, unit price, line total, item status such as cancelled or returned); fulfillment groups or shipments; payment or charge entries (amount, date when present); refunds or returns.

No host name, path, parameter, or key name is asserted here. Every profile value and every parser key is an implementation-time assumption that only the owner's run-time use can confirm (R1).

### 2.6 Capture envelope and defensive parser (fail closed)

Envelope sent to the sidecar per capture: `{ "kind": "json" | "html", "rule": "<capture rule id>", "body": "<text>" }`. The URL is not sent; the rule id is enough to select the parser and carries no account data.

Parser design for `quicken_helper/orders/adapters/target/` and `quicken_helper/orders/adapters/walmart/`:

1. Decode: `json.loads(body, parse_float=Decimal)`; a number that arrives as a JSON float is never converted through `float`. For an `html` capture, extract the single embedded JSON block by a fixed marker; zero or several matches is an unknown shape.
2. Strict typed readers: small helpers (`require_str`, `require_decimal`, `require_list`, `require_mapping`, `optional_*`) raise `UnknownShapeError(path, expected, found_type)`. A required key that is missing, a wrong JSON type, a non-finite or non-decimal amount, an unknown enumerated status, or an unparseable date is an error. Unknown extra keys are ignored.
3. Arithmetic check per order: sum of line totals equals the stated subtotal, and subtotal plus tax, shipping, and fees minus discounts equals the stated total, in exact `Decimal`. A mismatch marks the order `unreconciled` for review; it is not repaired.
4. All-or-nothing per submission: every capture of a submission is parsed before any import call. One `UnknownShapeError` fails the whole task with -32004 `input_parse_error` and `data = {"retailer", "reason": "unknown_shape", "rule", "path", "expected", "found_type"}`; nothing is imported.
5. Shape report without values: the error data may include a list of key paths with JSON type names (for example `orders[].lines[].quantity: string`) and no values. It gives the owner a way to report a changed shape without disclosing data.
6. Orders dated before the sync start date are dropped after parsing and counted in the result.
7. Body text is never logged, at any level, in Python or TypeScript.

## 3. Login and Challenge Detection

### 3.1 Pure state machine

Location: `desktop/shared/retailer-sync/sync-state.ts` (type and reducer, usable by main and renderer). A discriminated union on `state`, one instance per retailer:

| State | Fields | Meaning |
|---|---|---|
| `idle` | `lastOutcome` (`none`, `succeeded`, `cancelled`), `lastSyncedAt`, `ordersImported` | No sync in progress. |
| `syncing` | `phase` (`navigating`, `capturing`, `submitting`, `waiting_for_sidecar`), `captureCount` | The window is hidden; pages load and captures accumulate. |
| `login_required` | `fillOffered` (boolean) | A login page is shown to the user. |
| `challenge_shown` | none | A challenge or an unrecognized page is shown to the user. |
| `error` | `reason` (`no_expected_payload`, `unknown_shape`, `debugger_detached`, `navigation_blocked`, `load_failed`, `sidecar_unavailable`, `window_closed`) | Sync stopped; the next request starts again from `idle`. |

Events (reducer inputs): `sync_requested`, `page_classified` (`order_history`, `login`, `challenge`, `unknown`), `capture_accepted`, `page_settled`, `settle_timeout`, `submit_started`, `submit_busy`, `submit_succeeded`, `submit_failed`, `debugger_detached`, `load_failed`, `window_closed`, `cancel_requested`.

Rules:

- `syncing` + `page_classified(login)` goes to `login_required`; `syncing` + `page_classified(challenge | unknown)` goes to `challenge_shown`. Both show the retailer window (a side effect emitted by the controller, not by the reducer).
- `login_required` or `challenge_shown` + `page_classified(order_history)` goes back to `syncing` and hides the window. This is the only resume path; the user's own action in the page causes it.
- `login_required` + `page_classified(challenge)` goes to `challenge_shown`.
- `login_required` and `challenge_shown` have no timeout. They wait for the user and block nothing else.
- `syncing` + `settle_timeout` with zero accepted captures goes to `error(no_expected_payload)`.
- `submit_busy` (sidecar -32007) keeps `syncing` with phase `waiting_for_sidecar`; the controller retries through the injected `Timers`.
- `window_closed` in a paused state goes to `idle` with `lastOutcome: cancelled`.
- The reducer returns the next state and a list of effect descriptors (`show_window`, `hide_window`, `load_url`, `submit`, `publish_status`); the controller executes them through ports. The reducer has no Electron, timer, or clock access.

Per-retailer isolation: each retailer has its own state value, controller, window, session, and debugger. A pause sets only that retailer's state. The other retailer continues, and the main window and sidecar are unaffected.

### 3.2 Classification signals (generic)

Pure function `classifyPage(input, profile)` in `desktop/main/retailers/page-classifier.ts`. Inputs: main-frame URL after `did-navigate`, `did-redirect-navigation`, or `did-navigate-in-page`; the HTTP status of the main document; statuses of capture-rule responses; whether an expected payload arrived before the settle timeout.

| Signal | Classification |
|---|---|
| URL path matches a challenge pattern of the profile | `challenge` |
| Main document or a capture-rule response has status 403 or 429 | `challenge` |
| URL path matches a login pattern, or a capture-rule response has status 401 | `login` |
| URL matches the order-history patterns | `order_history` |
| Host in the allowlist but no pattern matches | `unknown` (treated as `challenge_shown`) |

Precedence is challenge, then login, then order history, so an ambiguous page is always handed to the user.

### 3.3 Never bypassing a challenge

In `login_required` and `challenge_shown` the controller performs no `loadURL`, no script execution other than the login fill of section 3.4 (login state only), no input events, and no retry. Capture stays filtered by the allowlist. No code path submits a form, and no code path reads or answers a challenge.

### 3.4 Optional password fill

Preconditions, all required: the per-retailer setting is enabled (default off, E3); the state is `login_required`; the main-frame URL is `https:`, its host is in the profile allowlist, and its path matches a login pattern at the moment of the fill; the credential store returns a password.

Options assessed:

| Option | Assessment |
|---|---|
| No fill; the persistent partition keeps the session, and the user types the password when the session expires | Lowest risk. Does not meet the acceptance criterion that an enabled stored password fills the login form. |
| `executeJavaScript` with a script that sets `input.value` | Runs in the page's main world, where page scripts can replace built-ins. The password is embedded in script source. Setting `value` does not raise the input events that framework-controlled fields rely on (general knowledge). Not recommended. |
| Fixed locator script in an isolated world, then `webContents.insertText` | Recommended. |

Recommended procedure:

1. Run one constant script with `executeJavaScriptInIsolatedWorld` (docs: runs in an isolated context selected by a world id). The script contains no secret and no interpolated value. It returns only a shape report: the count of visible password inputs in the main document and whether an identifier input is present. It focuses a field only on request (a constant argument selects `identifier` or `password`).
2. Proceed only when exactly one visible password input exists. Any other count leaves the form untouched.
3. Focus the field through the same script, re-check the URL preconditions, then call `webContents.insertText(secret)` (general knowledge: inserts text into the focused element). The secret is never placed in script source.
4. Never call a submit, a click, or a key event. The user presses the sign-in control.
5. One fill attempt per `login_required` entry. A later challenge page receives nothing, because the state is then `challenge_shown`.

Security implications to carry into the spec:

- The secret crosses from the sidecar to the main process over the standard-stream pipe in a JSON-RPC result. The method must be main-only (section 5.2). Plan check: confirm that `JsonRpcClient` and `NdjsonFramer` never log line content for a malformed or oversize line that could hold the result; `NdjsonFramer.discardOversize` logs lengths only, and the `JsonRpcClient` drop path was not read in full.
- The secret is held in a local variable for the duration of the fill and is not stored on any object, logged, or included in a status.
- The fill targets the main frame only. A password field inside a subframe is not filled.
- A page under the allowlisted host receives the password, which is the same exposure as the user typing it. The host allowlist and the `https:` check are the control against filling a foreign page.
- The login-form locator is generic (`input[type=password]`, standard `autocomplete` values) and is unverified against either retailer (R1). When it does not match, nothing is filled and the user types as usual.

## 4. Receipt Input

### 4.1 Licence baseline

No licence file exists in the repository: `LICENSE`, `LICENSE.md`, and `LICENSE.txt` were read and are absent, a `Glob` for `{LICENSE*,LICENCE*,COPYING*,NOTICE*,README*,*.spec}` returned only `docs/README.md`, and `pyproject.toml` and `package.json` declare no licence. The delegation's instruction to read `LICENSE` could not be met. The compatibility assessment is therefore: a permissive library licence adds only a notice obligation; a copyleft licence would constrain the terms of the whole distributed application. The orchestrator should record the missing licence file as an owner question; it does not block the library choice.

### 4.2 Library comparison

| Library | Licence (PyPI) | Latest release (PyPI) | Wheels | Dependencies (PyPI) | Packaging effect | Text layout |
|---|---|---|---|---|---|---|
| `pypdf` | BSD-3-Clause | 7.2.0; `requires_python >=3.10` | Pure Python (`py3-none-any` on every listed release; the 7.2.0 file list was not visible) | None on Python 3.11 and later; optional extras only | Smallest; no binary module; a hidden import is unlikely (general knowledge, to be confirmed by `Desktop packaging smoke`) | Plain mode and a layout mode that keeps column spacing (general knowledge; confirm the `extraction_mode="layout"` argument at plan time) |
| `pdfminer.six` | MIT | 20260107 (2026-01-07); `>=3.10` | Pure Python | `charset-normalizer`, `cryptography` (binary wheel) | Adds a compiled dependency | Strong layout analysis |
| `pdfplumber` | MIT (classifier) | 0.11.11 (2026-11-21) | Pure Python | `pdfminer.six` (exact pin), `Pillow`, `pypdfium2` (binary wheels) | Largest of the permissive options; three compiled dependencies | Best line and column tools of the permissive options |
| `pymupdf` | AGPL-3.0 or commercial | 2.2; `>=3.11` | Platform wheels including Windows | The fetched metadata lists several further packages | Large binary | Highest fidelity |

Recommendation: `pypdf`, added to `[tool.poetry.dependencies]`, with `poetry.lock` regenerated. Reasons: permissive licence, maintained, pure Python with no required dependency on the supported interpreters, lowest PyInstaller risk, and adequate line fidelity for text-layer receipts whose lines are single rows of description and amount. The pull request body states the dependency and reason (E13).

Rejected alternatives: `pymupdf` (AGPL terms for a distributed application); `pdfplumber` and `pdfminer.six` (compiled transitive dependencies in the frozen sidecar for layout capability a receipt line parse does not need). If layout-mode output proves insufficient on the owner's receipts, `pdfminer.six` is the fallback.

Boundary: `quicken_helper/orders/adapters/receipts/pdf_text.py` holds the only `pypdf` import: `extract_text(data: bytes) -> str` over `io.BytesIO`. An encrypted file, a file with no text layer, and a parser exception each raise a specific error mapped to -32004 with a reason (`encrypted_pdf`, `no_text_layer`, `invalid_pdf`). OCR is a non-goal.

### 4.3 Lossless numbered line parse

- Input text is split on line terminators only. Each line becomes `ReceiptLine(number, text)` with `number` starting at 1 and `text` unchanged (no trimming, no case change). Invariant: joining the `text` values with `\n` reproduces the input after newline normalization. A property test covers the invariant.
- Classification adds a `kind` to each line and never removes a line: `item`, `quantity_detail`, `deposit`, `discount`, `subtotal`, `tax`, `fee`, `tip`, `total`, `payment`, `other`.
- Amount token: an optional sign or currency symbol and digits with exactly two decimal places at the end of the line, converted with `Decimal(str)`. A line without an amount token is `other` or `quantity_detail`.

### 4.4 Quantity detection

- Count markers accepted as unambiguous: `<n> @ <price>`, `<n> x <price>`, `<n> for <price>` (group price), `QTY <n>`, with integer `n` of at least 1.
- Pack markers (`<n> PK`, `<n> CT`, `PACK OF <n>`) describe the product and never change the purchased quantity; they stay in the description.
- A count is accepted only when both conditions hold in exact `Decimal` arithmetic: the line identity holds (`n` times unit price equals the line total, or the group price equals the line total), and the receipt reconciles to its stated subtotal under that interpretation.
- A weighed line (decimal quantity and a per-unit rate) keeps quantity 1 and its line total; the weight stays in the description, because the product of weight and rate is rounded by the merchant.
- Otherwise the line is imported with quantity 1 and the stated line total.

### 4.5 Reconciliation and flags

- Candidate interpretations: each line whose role is not unique (for example an amount line that can be an item or a discount, or a count marker that can attach to the line above or below) contributes alternatives. The enumeration is bounded (a fixed cap on combinations; above the cap the receipt is flagged `too_many_interpretations`).
- Subtotal check: the sum of item lines minus discount lines equals the stated subtotal exactly. Deposit lines are included or excluded as one alternative, because merchants differ.
- Total check: subtotal plus tax lines, fee lines, tip, and any deposit lines not inside the subtotal equals the stated total exactly.
- Result: exactly one interpretation passes both checks: accepted. None passes: flag `unreconciled`. Several pass and differ in any item, quantity, or amount: flag `ambiguous`. A missing stated subtotal or total: flag `subtotal_missing` or `total_missing`.
- A flagged receipt is stored for review with every line and no guessed quantity; processing is never blocked by a prompt.
- Bottle deposits: a line with a deposit marker (`DEPOSIT`, `BOTTLE DEP`, `CRV`, `REDEMPTION`) is its own line of kind `deposit`, linked to the nearest preceding item line by line number so that child 6 can keep the deposit with its item (E9).
- Merchant and purchase date: taken from the user-entered fields when present, otherwise from the first matching header lines; when neither yields a value the receipt is flagged `merchant_missing` or `date_missing`.
- Money type: `decimal.Decimal` in every module; no `float` appears in the package. Amounts cross the protocol as strings.

Module split under `quicken_helper/orders/adapters/receipts/`: `lines.py` (numbered lines, classification), `amounts.py` (tokens), `quantities.py` (markers), `reconcile.py` (interpretations and checks), `parser.py` (orchestration and result type), `pdf_text.py` (I/O boundary), `adapter.py` (`OrderSourceAdapter` implementation).

## 5. Sidecar Methods and Renderer Panels

### 5.1 Assumptions about children 1 and 3 (not on this branch)

| Assumed name | Source text | Use here |
|---|---|---|
| `Order`, `OrderItem`, `OrderCharge` in `quicken_helper/orders/` | E6 | Adapter output. |
| `OrderSourceAdapter` protocol | E6 | Implemented by the Target, Walmart, and receipt adapters. Assumed to accept a raw input and return orders plus review flags. |
| An idempotent import service keyed by retailer and order identifier | E6 | Called once per submission after all parsing succeeds. Assumed to return created, updated, and unchanged counts and to accept review flags on an order. |
| A link from a line to another line, or an item attribute for a deposit | E6 does not state one | Needed for deposit lines. If absent, the deposit is a separate item whose description names the linked line. |
| Method namespace `orders.*` for child 3 | E12, E14 | This feature uses `orders.sync.*` and `orders.receipts.*`. A collision is resolved at spec time. |
| Typed settings accessors including the sync start date and a per-retailer password-fill flag | E3, E6 | Read in Python by the handlers. |
| `CredentialStore` with get, set, and delete by service and key | E3 | Read for the login fill. |
| Sidecar methods to write a retailer credential and the fill flag | E3 does not state them | If child 1 exposes none, this feature adds the two write methods of section 5.2. |
| `desktop/renderer/orders/sources.ts` exporting a list of `{ id, title, Panel }` entries | E14 | One entry per panel. |
| Migration registration for a new table | E2 | One table for per-retailer sync history. |

Each assumption is re-read against the merged child before planning the affected task; a mismatch is a `premise_falsified` stop.

### 5.2 Methods (additive; `protocol_version` stays `1.0`)

| Method | Caller | Kind | Params | Result |
|---|---|---|---|---|
| `orders.sync.submit` | main only | long-running | `retailer` (`target`, `walmart`); `captured_at` (date-time string from the injected clock); `captures` (1 to 200 items of `{kind, rule, body}`) | `TaskRef`; `finished_result`: `retailer`, `orders_parsed`, `orders_created`, `orders_updated`, `orders_unchanged`, `orders_before_start_date`, `orders_flagged` |
| `orders.sync.status` | renderer | synchronous | none | `retailers`: one entry per retailer with `retailer`, `last_success_at` or null, `last_result` or null, `last_error` (`code`, `reason`) or null, `sync_start_date`, `password_fill_enabled` |
| `orders.sync.login_secret` | main only | synchronous | `retailer` | `{enabled: false}` or `{enabled: true, username, password}` |
| `orders.receipts.import` | renderer | long-running | `source`: `{kind: "text", text}` or `{kind: "pdf_path", path}`; optional `merchant`, `purchase_date` | `TaskRef`; `finished_result`: `status` (`imported`, `flagged`), `flags`, `line_count`, `item_count`, `lines` (`number`, `text`, `kind`) |
| `orders.sync.set_login` and `orders.sync.clear_login` | renderer | synchronous | `retailer`, `username`, `password`; or `retailer` | `{stored: true}`; `{cleared: true}`. Only if child 1 provides no equivalent. The renderer can write and clear a credential and can never read one. |

Error mapping uses existing D4 codes only: -32602 for params, -32004 `input_parse_error` for an unknown shape or an unreadable PDF, -32003 `io_error` for a file read failure, -32002 `invalid_state` when storage is unavailable.

Main-only methods: replace the prefix rule in `desktop/shared/ipc/channels.ts` with an explicit main-only set (`system.*` plus `orders.sync.submit` and `orders.sync.login_secret`). The contract test "renderer allowlist equals method map keys minus system methods" and the allowlist length assertions change accordingly.

Busy gate: the sidecar runs one task at a time and answers -32007 to every non-control method meanwhile. A start-up sync can coincide with a user task. The submit queue in the main process retries on -32007 through the injected `Timers`; `orders.sync.login_secret` is retried the same way. The renderer panel treats -32007 from `orders.sync.status` as "status unavailable while a task runs".

### 5.3 How PDF content crosses JSON-RPC

Recommendation: send a path, not bytes. The renderer obtains the path from the existing `openFile` bridge member, and the sidecar reads the file through a new injected `SidecarServices` callable (`read_bytes`), which is the pattern of `session.load_qif` and `session.load_excel`. The handler rejects a file larger than 20 MiB before reading it fully (-32602 with reason `too_large`). The issue text says "PDF bytes"; the spec should say "a PDF file".

If the owner requires bytes on the wire: base64 in a `pdf_base64` string with a cap of 8 MiB decoded (about 10.7 MiB encoded, below the 16 MiB line limit of `NdjsonFramer` in the other direction), validated with strict decoding, -32602 above the cap. Rejected as the default because of the size inflation, the renderer memory cost, and because the content would appear in any future request logging.

Pasted text is capped at 1 MiB of characters (-32602 above it).

### 5.4 Sync control between renderer and main

The live state machine is in the main process, so the renderer needs a route that does not pass through the sidecar:

- New renderer-to-main channel `quicken-helper:retailer-sync` with a command object `{ action, retailer }`; `action` is one of `start`, `cancel`, `show_window`, `get_status`; `retailer` is one of `target`, `walmart`. The handler checks the sender first, then both values against literal sets, and resolves to an `InvokeOutcome`.
- New main-to-renderer channel `quicken-helper:retailer-sync-status` carrying the state of section 3.1.
- Two new members on `window.quickenHelper` (`retailerSync(command)`, `onRetailerSyncStatus(listener)`) with shape guards in `createBridge`. D7's single-object rule is kept; the member count and channel count assertions in the existing tests change from six and four.
- Start-up sync: after the sidecar status first becomes `ready`, the main process dispatches `sync_requested` for each retailer whose session has been used before.

### 5.5 Renderer panels

- `desktop/renderer/orders/retailer-sync/RetailerSyncPanel.tsx` (shared presentational component), `retailerSyncView.ts` (pure mapping of state to label, detail text, and enabled actions), `useRetailerSync.ts` (subscription hook over the bridge and `orders.sync.status`).
- `desktop/renderer/orders/target/TargetSyncPanel.tsx` and `desktop/renderer/orders/walmart/WalmartSyncPanel.tsx`: one component file each, binding the retailer identifier and title (E14: each panel in its own component files).
- `desktop/renderer/orders/receipts/ReceiptImportPanel.tsx`, `receiptImportState.ts` (reducer: idle, running, imported, flagged, failed), `receiptImportParams.ts` (pure param building and client-side limits).
- Three entries in `desktop/renderer/orders/sources.ts`.
- Status display per retailer: the five states with one sentence each, last successful sync time, imported count, a `Sync now` action (idle and error), a `Show window` action (login required and challenge shown), and a `Cancel` action (syncing and paused states).

## 6. Requirements Mapping

| Acceptance criterion (issue draft) | Design element |
|---|---|
| Sync on demand and at start, one persistent partition per retailer, no background service | 2.1, 5.4; no timer-driven sync exists |
| Login or challenge pauses that retailer, shows the window, never bypassed | 3.1 to 3.3 |
| Payloads parsed into the E6 model and imported idempotently from the start date | 2.6, 5.2 (`orders.sync.submit`) |
| Passwords off by default; fill the login form only; no preload; no retailer content in the renderer | 2.1, 3.4, 5.2, 5.4 |
| Receipt import (text or PDF), lossless lines, exact quantity reconciliation, tax and fees, deposits, flags | 4.3 to 4.5, 5.2, 5.3 |
| Additive methods with schemas, examples, contract tests on both sides | 5.2, 1.5 |
| Panels registered in the source registry with per-retailer status | 5.5 |
| Synthetic fixtures only | 8, Automation Feasibility |

## Numeric Derivation Evidence

Claim N1: the v1 contract tree on this branch holds 21 schema files, of which 16 are method schemas.

- Complete Family: every file matching `*.schema.json` under `contracts/sidecar-protocol/v1/`, in the root, `methods/`, and `notifications/`.
- Exhaustive Search Scope: `contracts/sidecar-protocol/v1/**/*`.
- Inclusion Rules: file name ends in `.schema.json`.
- Exclusion Rules: files under `examples/` (none ends in `.schema.json`).
- Primary Search Strategy or Query Expression: `Glob` `contracts/sidecar-protocol/v1/**/*`, filtered by the suffix.
- Primary Member Set: root: `common`, `envelope`, `errors`; methods: `convert.run`, `match.categories.list`, `match.categories.pair`, `match.categories.run`, `match.categories.unpair`, `match.transactions.list`, `match.transactions.pair`, `match.transactions.run`, `match.transactions.unpair`, `session.load_excel`, `session.load_qif`, `session.save`, `system.handshake`, `system.ping`, `system.shutdown`, `task.cancel`; notifications: `task.finished`, `task.progress`.
- Primary Count: 3 + 16 + 2 = 21.
- Cross-check Search Strategy or Query Expression: read of the code-side enumerations: `methodNameRecord` in `desktop/shared/protocol/v1-methods.ts` and `D3_METHODS` in `tests/sidecar/sidecar_harness.py` (methods); `NotificationMap` in `v1-methods.ts` (notifications); the three root schema names referenced by `$ref` in `methods/session.load_qif.schema.json` (`common`, `envelope`) and by the module description of `tests/sidecar/test_sidecar_contract.py` and epic D2 (`errors`).
- Cross-check Member Set: methods: the same 16 names in both `methodNameRecord` and `D3_METHODS`; notifications: `task.progress`, `task.finished`; root: `common`, `envelope`, `errors`.
- Cross-check Count: 16 + 2 + 3 = 21, equal to the literal asserted in `test_contract_completeness`.
- Member-set Comparison: the normalized sets are identical (16 methods, 2 notifications, 3 root schemas).

Derived from N1: the renderer allowlist holds 13 names (16 minus the three `system.` names), which matches the literal in `tests/desktop/shared/ipc/channels.test.ts`.

Withheld: no post-change absolute count is proposed for a `spec.md` acceptance criterion. The totals after this feature depend on the methods that children 3, 4, 5, 6, and 8 add and on the merge order, which cannot be enumerated on this branch. The spec should state this feature's own additions by name (four methods, or six with the credential write methods) and require the literal counts to be updated to the values read from the tree at execution time.

## 7. Size Estimate and Task Grouping

| Area | New production files | Modified production files | Test files (new or modified) |
|---|---|---|---|
| Python receipts (`orders/adapters/receipts/`) | 8 | 0 | 7 |
| Python retailer adapters (`target/`, `walmart/`, shared strict readers) | 7 | 0 | 5 |
| Python sync history (repository, migration) | 2 | 0 | 2 |
| Python sidecar (handlers, param readers, services, dispatcher) | 3 | 3 | 5 |
| Contracts (4 to 6 schemas, 10 to 14 examples) | 14 to 20 data files | 0 | 4 modified contract and harness tests |
| TypeScript shared (state machine, types, channels, bridge API, method map) | 2 | 3 | 5 |
| TypeScript main (profiles, classifier, capture filter, debugger adapter, window options, controller, login fill, submit queue, IPC handlers, entry wiring, ports) | 10 | 3 | 13 |
| TypeScript preload | 0 | 1 | 2 |
| TypeScript renderer (panels, hooks, reducers, registry entry) | 8 | 1 | 8 |
| Configuration (`pyproject.toml`, `poetry.lock`, `jest.config.cjs`, `package.json` if a hidden import is needed) | 0 | 3 to 4 | 0 |

Estimate: about 40 new and 11 modified production files and about 50 test files. This does not fit an atomic plan of at most 20 tasks and 250 lines. The plan needs a `## Size Justification`.

Proposed grouping (about 32 tasks):

- Phase 0: baselines (Black, Ruff, Pyright, pytest with coverage, TypeScript format, lint, typecheck, architecture, Jest with coverage) and re-read of the merged child 1 and child 3 interfaces.
- Phase 1, receipts (Python, no Electron): amounts and lines; quantities; reconciliation; parser; PDF boundary and dependency; adapter. 6 tasks plus gate.
- Phase 2, retailer adapters (Python): strict readers and shape report; Target parser; Walmart parser; adapters and all-or-nothing import; sync history repository and migration. 5 tasks plus gate.
- Phase 3, protocol: schemas and examples; Python handlers, readers, services, dispatcher; Python contract tests and harness; TypeScript method map, main-only set, and contract tests. 5 tasks plus gate.
- Phase 4, sync engine (TypeScript main and shared): state machine; profiles and classifier; capture filter and debugger adapter; window options and guards; login fill; submit queue; controller. 7 tasks plus gate.
- Phase 5, IPC, bridge, and panels: channels, handlers, and bridge members; entry wiring and `jest.config.cjs` entries; retailer panels; receipt panel; registry entries. 5 tasks plus gate.
- Phase 6: final QA loop, coverage comparison per modified file, packaging smoke evidence from CI, acceptance check.

The seam between Phase 1 and the rest is clean: receipts depend on child 3 only and not on Electron. If the planner's size limit is treated as hard, the feature splits there into two plans (receipts; session sync), which requires an epic-level decision because the manifest lists one child.

## 8. Testing Implications

Separation of pure logic from wiring:

- Python pure modules (receipt modules, retailer parsers, strict readers) take text or decoded values and return dataclasses. Tests use literal strings. The PDF boundary is tested with PDF bytes built in memory by `pypdf`'s writer (general knowledge: `PdfWriter` can write to `io.BytesIO`; confirm at plan time that it can produce a text-layer page without a font file, otherwise commit one small synthetic binary fixture and read it in binary mode). Handlers are tested with `make_handler_context` and `InlineExecutor` from `tests/sidecar/sidecar_harness.py`, with fakes for the import service, the credential store, the settings accessors, and `read_bytes`. Storage tests use in-memory SQLite (E2).
- TypeScript pure modules (`sync-state`, `page-classifier`, capture filter, view mapping, reducers) are tested as functions. The controller, debugger adapter, login fill, and submit queue depend on new type-only ports added to `desktop/main/ports.ts` (`DebuggerLike`, `RetailerWebContentsLike`, `RetailerWindowLike`) and are tested with fakes beside `tests/desktop/support/`. Timeouts use `tests/desktop/support/fake-scheduler.ts`; time uses the `Clock` port. The ESLint determinism rule in `eslint.config.mjs` bans `Date.now`, `setTimeout`, `setInterval`, and `Math.random` outside the two adapter files.
- `desktop/main/index.ts` stays wiring only. `tests/desktop/main/index.test.ts` mocks the `electron` module; its factory gains `session.fromPartition` and a second window kind.
- Renderer panels are tested in `jsdom` with `tests/desktop/support/fake-quicken-helper-api.ts` extended by the two new members; one test per state.
- Property tests (`hypothesis`, already a development dependency): line-parse losslessness; reconciliation never accepts an interpretation whose sums differ from the stated values; a parser never returns orders for an input that lacks a required key.
- No temporary files, no real waits, no network, no real retailer host name in a fixture request. Fixtures are synthetic and visibly invented (for example a description `Example Widget 6 PK`, an order identifier `SYN-ORDER-0001`).

Coverage:

- Thresholds are 85% line and 75% branch per new or modified production file (`CLAUDE.md`).
- `jest.config.cjs`: `collectCoverageFrom` includes every `desktop/**/*.{ts,tsx}` file, and the `coverageThreshold` glob key `./desktop/**/*.{ts,tsx}` applies both thresholds to each matched file, so a new file without tests fails the run at 0%. The file also keeps explicit per-file entries grouped by feature; this feature adds one array for its files. Type-only modules have no entry by the existing convention.
- Python: `[tool.coverage.run]` measures `quicken_helper` with branches. Modified files `quicken_helper/sidecar/dispatcher.py`, `context.py`, and `payloads.py` must keep their per-file figures; read their records in `artifacts/python/lcov.info` from the Phase 0 baseline before planning the edits. New param readers go into a new module to keep `payloads.py` unchanged where possible.

## Automation Feasibility

| Human interaction | Where it occurs | Classification |
|---|---|---|
| Retailer login (user name and password entry, sign-in) | Retailer window of the shipped application | Run-time user action. Not an agent-run step. The optional fill inserts stored text and never submits. |
| CAPTCHA | Retailer window | Run-time user action. Never read, answered, or retried by code. |
| Multi-factor code entry | Retailer window | Run-time user action. |
| Identity or device verification pages | Retailer window | Run-time user action. |
| Opting in to a stored password and entering it | Renderer panel | Run-time user action. |
| Choosing a PDF or pasting receipt text | Renderer panel and file dialog | Run-time user action. |

Confirmation for implementation, testing, and CI:

- No implementation step needs a retailer account, a retailer page, or a human. Every module is built against ports and synthetic fixtures.
- No test contacts a network. Electron is mocked in the entry test only; every other module is tested with fakes.
- CI needs no secret and no display: the existing jobs (`quality-checks7`, `desktop / TypeScript toolchain`, `Desktop packaging smoke`) run the new code unchanged. The packaging smoke job verifies that the frozen sidecar still starts with the PDF library bundled.
- Not automatable, and outside implementation, testing, and CI: confirming that the retailer profiles (URLs, capture rules, patterns) and the parsers match the live sites. Only the owner's run-time use can show this. The design reports a mismatch as a fail-closed error with a value-free shape report. The spec should state this limit as a known risk and should not make live-site correctness an acceptance criterion.

## Risks and Open Questions

- R1 (high): retailer URLs, capture rules, login and challenge patterns, and payload key names cannot be observed during research, implementation, or CI. The first real sync is likely to end in `error(no_expected_payload)` or `unknown_shape` until the owner supplies value-free shape reports and the profiles and parsers are adjusted in a follow-up. Owner decision needed: accept this, or provide synthetic shape descriptions (key paths and types only, no values) before planning.
- R2: retailer terms of use may restrict automated access to account pages. The design limits itself to loading pages in the user's own session and reading responses the page requested. This is an owner decision, not a technical finding.
- R3: the debugger detaches when DevTools opens; the retailer window must not offer DevTools in packaged builds.
- R4: children 3, 4, 5, 6, and 8 edit the same protocol files and literal counts (section 1.5). Merge conflicts are expected; the plan re-reads the literals at execution time.
- R5: no licence file exists in the repository (section 4.1).
- Q1: at start-up, should a `login_required` state open the retailer window immediately, or show only the status with a `Show window` action? The issue text says the window is shown; the owner rule on minimal interaction favors the status-only form at start-up.
- Q2: does child 1 expose sidecar methods to store a retailer credential and the fill flag (section 5.1)?
- Q3: path or bytes for PDF input (section 5.3).

## Pre-Mortem

- Review checklists: a reviewer could find retailer content reaching the renderer, a secret in a log line, a missing sender check on the new channel, or a `float` in a money path. Mitigation: the plan carries explicit tests for each (status payload shape test, a log-capture test for the fill and submit paths, sender-check tests for the new handler, a source scan test for `float(` in the three adapter packages).
- Coverage: a new TypeScript file with no test fails the per-file glob threshold at 0%, and edits to `dispatcher.py`, `context.py`, `payloads.py`, `index.ts`, `channels.ts`, and `create-bridge.ts` can lower their per-file figures. Mitigation: each production file lands in the same task as its test; the Phase 0 baseline records per-file figures for every file to be modified; `jest.config.cjs` gains the explicit entries in the task that adds the files.
- Mirror parity: not applicable to harness mirrors, because no pushed-down or generated harness file is edited. The equivalent risk is protocol parity: `v1-methods.ts`, the schemas, `D3_METHODS`, the example set, and the literal counts must change together. Mitigation: one phase (Phase 3) owns all of them, and both contract suites are in its gate.
- File size: `desktop/main/sidecar-lifecycle.ts` is 466 lines and `tests/desktop/contracts/protocol-v1.contract.test.ts` is 406 lines; new fixtures push the contract test toward the 500-line guidance tier, and a single controller module could exceed it. Mitigation: new logic goes into new modules as listed in section 7; new method fixtures go into a separate contract test file if the existing one would pass 500 lines.
- Test isolation: risks are a real timer in a settle timeout, a temporary file for a PDF fixture, module-level state in a retailer controller, and a leaked `jest.mock("electron")`. Mitigation: `Timers` and `Clock` ports only; PDF bytes in memory; one controller instance per test; the Electron mock stays in `index.test.ts`.
- CI-only behavior: the frozen sidecar may lack a module that `pypdf` imports lazily, which only `Desktop packaging smoke` shows; the static job runs on Linux while tests run on Windows, so a path-separator assumption in a profile or fixture can pass in one and fail in the other; `poetry check --lock` fails if `poetry.lock` is not regenerated. Mitigation: the dependency task regenerates the lock and names the smoke job as its evidence; URL handling uses the `URL` class and no file-system path logic.
- Evidence: the research stamp is not a clock reading; live-site behavior cannot be evidenced; a count asserted from this branch would be stale after sibling merges. Mitigation: the orchestrator renames this file if required; the spec excludes live-site correctness from acceptance; counts are read from the tree at execution time and recorded under `evidence/qa-gates/`.
