# Remediation Inputs: Fan-In Merge Conflict with Integration Branch (#64 vs #67)

Timestamp: 2026-12-05T07-47
Severity: Blocking
Remediation-Mode: proportionate
Finding-Scope: design

## Conflicting Refs

- Feature head: `2f29931` on `feature/order-model-matcher-64-r2` (issue #64, order model and matcher).
- Integration tip: `8145e04` on `epic/all-in-one-helper-integration`, which now carries child #67 (category configuration).
- Merge base: `e206667`.
- Command: `git merge --no-commit --no-ff origin/epic/all-in-one-helper-integration`
- EXIT_CODE: 1 (content conflicts). The trial merge was aborted with `git merge --abort`; the tree was clean and HEAD remained `2f29931` afterwards.

## Conflicted Files

`git diff --name-only --diff-filter=U`:

1. `contracts/sidecar-protocol/v1/common.schema.json`
2. `desktop/renderer/app.tsx`
3. `desktop/shared/protocol/v1-methods.ts`
4. `jest.config.cjs`
5. `quicken_helper/sidecar/context.py`
6. `quicken_helper/sidecar/dispatcher.py`
7. `tests/desktop/contracts/protocol-v1.contract.test.ts`
8. `tests/sidecar/test_sidecar_contract.py`
9. `tests/sidecar/test_sidecar_dispatcher.py`

Files that merged without conflict markers but both sides edited: `.claude/agent-memory/atomic-planner/feedback_plan_design_traps.md`, `tests/sidecar/sidecar_harness.py`, `tests/sidecar/test_sidecar_context.py`.

## Conflict Excerpts per File

In each excerpt `HEAD` is #64 and `origin/epic/all-in-one-helper-integration` is #67. Long hunks are abbreviated with `...`; the abbreviated lines are additive definitions of the named side.

### contracts/sidecar-protocol/v1/common.schema.json

Three adjacent hunks in `$defs`, after `storage_status`. Both sides append new `$defs` entries at the same position, so the closing lines of each side's last definition interleave.

```text
<<<<<<< HEAD
    "decimal_or_null": { "oneOf": [ { "$ref": "#/$defs/decimal" }, { "type": "null" } ] },
    "orders_target_kind": { ... enum charge | refund | implied },
    "orders_match_status": { ... enum matched | partial | review | unmatched | excluded },
    "orders_transaction_key": { "type": "string", "pattern": "^[0-9a-f]{64}$" },
    "orders_order_summary": { ... },
    "orders_order_detail": { ... items, charges, refunds, matches, reviews ... },
    "orders_match_row": { ... },
    "orders_review_row": { ... "candidate_keys": { "type": "array", "items": {
            "$ref": "#/$defs/orders_transaction_key"
=======
    "validation_issue": { ... code, element_path, reason },
    "validation_result": { ... "issues": { "type": "array", "items": {
            "$ref": "#/$defs/validation_issue"
>>>>>>> origin/epic/all-in-one-helper-integration
          }
        }
      },
      "additionalProperties": false,
      "required": [
<<<<<<< HEAD
        "retailer", "order_id", "target_kind", "target_position",
        "expected_amount", "reason", "candidate_keys"
      ]
    },
    "orders_candidate_transaction": { ... transaction_key, account, date, amount,
        "payee": {
          "type": "string"
=======
        "valid", "issues"
      ]
    },
    "definition_version": { ... content_hash, recorded_at, category_count, group_count,
        "source": { "type": "string", "enum": [ "working_copy", "shipped_default" ]
>>>>>>> origin/epic/all-in-one-helper-integration
        }
      },
      "additionalProperties": false,
      "required": [
<<<<<<< HEAD
        "transaction_key", "account", "date", "amount", "payee"
=======
        "content_hash", "recorded_at", "category_count", "group_count", "source"
      ]
    },
    "definition_version_active": { ... source enum working_copy | history | shipped_default },
    "family_profile": { ... schema_version const 1, children (maxItems 20), celebration_dates (maxItems 50) ...
      "required": [
        "schema_version", "children", "celebration_dates"
>>>>>>> origin/epic/all-in-one-helper-integration
      ]
    }
  }
```

Definitions to keep: #64 `decimal_or_null`, `orders_target_kind`, `orders_match_status`, `orders_transaction_key`, `orders_order_summary`, `orders_order_detail`, `orders_match_row`, `orders_review_row`, `orders_candidate_transaction`; #67 `validation_issue`, `validation_result`, `definition_version`, `definition_version_active`, `family_profile`.

### desktop/renderer/app.tsx

Two hunks: the view import and the component doc comment. The JSX body auto-merged and already renders both `<OrdersView />` (inside `MergeApiProvider`) and `<SettingsViewHost />`, so both imports are required.

```text
import { MergeView } from "./merge/MergeView";
<<<<<<< HEAD
import { OrdersView } from "./orders/OrdersView";
=======
import { SettingsViewHost } from "./settings/SettingsViewHost";
>>>>>>> origin/epic/all-in-one-helper-integration
```

```text
 * The application root: a main landmark that holds the page heading and, inside the
<<<<<<< HEAD
 * desktop shell, the sidecar status banner, the Merge view, and the Orders view.
=======
 * desktop shell, the sidecar status banner, the Convert and Merge views, and the settings
 * view.
>>>>>>> origin/epic/all-in-one-helper-integration
```

### desktop/shared/protocol/v1-methods.ts

One hunk after `StorageStatusResult`, before `MethodMap`. Both sides add result and payload types at the same position. The `MethodMap` body outside the hunk auto-merged with entries of both sides.

```text
<<<<<<< HEAD
/** The derived match status of an order (`orders_match_status`). */
export type OrdersMatchStatus = ...
export type OrdersTargetKind = ...
export interface OrdersTarget { ... }
export interface OrdersOrderSummary { ... }
export interface OrdersOrderItem { ... }
export interface OrdersOrderCharge { ... }
export interface OrdersOrderRefund { ... }
export interface OrdersMatchRow extends OrdersTarget { ... }
export interface OrdersReviewRow extends OrdersTarget { ... }
export interface OrdersCandidateTransaction { ... }
export interface OrdersOrderDetail extends OrdersOrderSummary { ... }
/** Result of `orders.match.list`. */
export interface OrdersMatchListResult {
  readonly matches: readonly OrdersMatchRow[];
  readonly reviews: readonly OrdersReviewRow[];
  readonly candidates: readonly OrdersCandidateTransaction[];
=======
export interface ValidationIssue { ... }
export interface ValidationResultDocument { ... }
export interface DefinitionVersion { ... }
export interface DefinitionVersionActive extends Omit<DefinitionVersion, "source"> { ... }
export interface FamilyProfileDocument { ... }
export interface DefinitionStatusResult { ... }
export interface DefinitionReloadResult { ... }
export interface VersionsListResult { ... }
export interface ProfileGetResult { ... }
/** Parameters and result of `categories.profile.set`. */
export interface ProfileSetParams {
  readonly profile: FamilyProfileDocument;
>>>>>>> origin/epic/all-in-one-helper-integration
}

/** Every v1 method name mapped to its parameter and result types (D3). */
export interface MethodMap {
  "categories.definition.reload": { ... };
```

### jest.config.cjs

Two hunks: the production-file list constant and its spread into `perFileThresholds`.

```text
<<<<<<< HEAD
// Production files of the Orders view (issue 64), each held to both thresholds by an
// explicit entry.
const ordersProductionFiles = [
  "desktop/renderer/orders/OrdersView.tsx",
  "desktop/renderer/orders/ordersFormat.ts",
  "desktop/renderer/orders/ordersReducer.ts",
  "desktop/renderer/orders/sources.ts",
=======
// Executable production files of the settings view (issue 67), each held to both
// thresholds by an explicit entry. The type-only module
// desktop/renderer/settings/settingsApi.ts has no executable code and no coverage entry.
const settingsProductionFiles = [
  "desktop/renderer/settings/DefinitionStatusPanel.tsx",
  "desktop/renderer/settings/FamilyProfileEditor.tsx",
  "desktop/renderer/settings/SettingsView.tsx",
  "desktop/renderer/settings/SettingsViewHost.tsx",
  "desktop/renderer/settings/familyProfileForm.ts",
  "desktop/renderer/settings/settingsApiAdapter.ts",
  "desktop/renderer/settings/settingsState.ts",
>>>>>>> origin/epic/all-in-one-helper-integration
];
```

```text
    ...mergeProductionFiles,
<<<<<<< HEAD
    ...ordersProductionFiles,
=======
    ...settingsProductionFiles,
>>>>>>> origin/epic/all-in-one-helper-integration
  ].map((file) => [
```

### quicken_helper/sidecar/context.py

Four hunks in `SidecarServices` and `SidecarState`.

```text
        storage_status: ``(refresh)`` storage status (``storage.status``); the
            default builds the storage selector lazily.
<<<<<<< HEAD
        orders_backend: Builds the ``OrdersBackend``; called by
            ``SidecarState.require_orders`` on the first ``orders.*`` request
            and again on the first one after each successful
            ``settings.update``.
=======
        open_category_services: Builds the category services on the first
            ``categories.*`` call; the default is
            ``binding.open_category_services``.
>>>>>>> origin/epic/all-in-one-helper-integration
```

```text
    storage_status: Callable[[bool], StorageStatus] = default_storage_status
<<<<<<< HEAD
    orders_backend: Callable[[], OrdersBackend] = default_orders_backend
=======
    open_category_services: Callable[[], CategoryServices] = open_category_services
>>>>>>> origin/epic/all-in-one-helper-integration
```

```text
        category_session: The category matching session, or ``None``.
<<<<<<< HEAD
        orders_backend: The orders backend once built, or ``None``; built on
            the first ``orders.*`` request and dropped after each successful
            ``settings.update``.
=======
        categories: The category services, built by the first ``categories.*``
            call and kept for the process, or ``None`` before that call.
>>>>>>> origin/epic/all-in-one-helper-integration
```

```text
    category_session: CategoryMatchSession | None = None
<<<<<<< HEAD
    orders_backend: OrdersBackend | None = None

    def require_orders(self, factory: Callable[[], OrdersBackend]) -> OrdersBackend:
        ... builds and caches the backend; maps StorageUnavailableError to -32002 ...
    def drop_orders_backend(self) -> None:
        ... discards the cached backend after a settings change ...
        self.orders_backend = None
=======
    categories: CategoryServices | None = None
>>>>>>> origin/epic/all-in-one-helper-integration

    def drop_match_sessions(self) -> None:
```

### quicken_helper/sidecar/dispatcher.py

Two hunks: the module docstring method count and the handler table. The imports of `CATEGORY_HANDLERS` and `ORDERS_HANDLERS` auto-merged.

```text
- A method outside the 25 served names (the 16 D3 methods, ``settings.get``,
<<<<<<< HEAD
  ``settings.update``, ``storage.status``, and the six ``orders.*`` methods)
  is -32601. While a task is registered, every method except the four
  control methods is -32007 (SD7).
=======
  ``settings.update``, ``storage.status``, and the six ``categories.*`` methods)
  is -32601. While a task is registered, every method except the four control
  methods is -32007 (SD7).
>>>>>>> origin/epic/all-in-one-helper-integration
```

```text
            **SETTINGS_HANDLERS,
<<<<<<< HEAD
            **ORDERS_HANDLERS,
=======
            **CATEGORY_HANDLERS,
>>>>>>> origin/epic/all-in-one-helper-integration
        }
```

The method count stated outside the hunks ("25 served names", `_handlers: The 25 served methods by name.`) is 25 on each side; with both sets registered it is 31.

### tests/desktop/contracts/protocol-v1.contract.test.ts

One hunk: shared synthetic fixtures declared before `methodFixtures`.

```text
<<<<<<< HEAD
// Synthetic orders payloads shared by the orders fixtures below.
const orderTarget = { retailer: "example-retailer", order_id: "SYN-ORDER-0001", target_kind: "charge", target_position: 0 } as const;
const orderSummary: OrdersOrderSummary = { ... };
const orderMatch: OrdersMatchRow = { ...orderTarget, ... status: "manual" };
const orderReview: OrdersReviewRow = {
  ...orderTarget,
  target_kind: "refund",
  expected_amount: "40.00",
  reason: "ambiguous",
  candidate_keys: ["cd".repeat(32), "ef".repeat(32)],
=======
const activeVersion: DefinitionVersionActive = { content_hash: "a".repeat(64), ... source: "history" };
const validResult: ValidationResultDocument = { valid: true, issues: [] };
const familyProfile: FamilyProfileDocument = {
  schema_version: 1,
  children: [ ... ],
  celebration_dates: [{ month: 9, day: 10 }],
>>>>>>> origin/epic/all-in-one-helper-integration
};
```

### tests/sidecar/test_sidecar_contract.py

Three hunks: the module docstring, the `Session` services, and the start of `drive_all_methods`.

```text
that every message the dispatcher writes for all 25 methods and both
<<<<<<< HEAD
notifications validates. Services are in-memory fakes, the orders backend runs
over an in-memory database, and tasks run inline.
=======
notifications validates. Services are in-memory fakes and tasks run inline.
>>>>>>> origin/epic/all-in-one-helper-integration
```

```text
            storage_status=lambda refresh: StorageStatus(...),
<<<<<<< HEAD
            orders_backend=lambda: self.orders.backend,
=======
            open_category_services=CategoryServicesFactory(),
>>>>>>> origin/epic/all-in-one-helper-integration
        )
        ...
        state = SidecarState(orders_backend=self.orders.backend)
```

```text
def drive_all_methods(session: Session) -> None:
    """Send each of the 25 methods at least once, in an order that succeeds."""
<<<<<<< HEAD
    target: JsonObject = {
        "retailer": RETAILER,
        "order_id": ORDER_ID,
        "target_kind": "charge",
        "target_position": 0,
    }
=======
>>>>>>> origin/epic/all-in-one-helper-integration
    session.send("system.handshake", {"protocol_version": "1.0"})
    session.send("system.ping")
    session.send("categories.definition.status")
    ...
```

### tests/sidecar/test_sidecar_dispatcher.py

One hunk: the docstring of `test_handshake_lists_sorted_d3_methods`.

```text
def test_handshake_lists_sorted_d3_methods() -> None:
<<<<<<< HEAD
    """The handshake reports version 1.0, the package version, and the 25 sorted D3 names."""
=======
    """The handshake reports version 1.0, the package version, and the 25 sorted names."""
>>>>>>> origin/epic/all-in-one-helper-integration
```

### Semantic conflicts in auto-merged text

Each side counts 25 request methods (19 shared plus its own 6). The merged method set is 31. These locations state 25 and need the merged count:

- `tests/sidecar/sidecar_harness.py`: the comment above `D3_METHODS` says 25; the auto-merged list holds 31 names, including the six `categories.*` and six `orders.*` methods.
- `tests/desktop/shared/protocol/v1-methods.test.ts`: test `METHOD_NAMES lists the twenty-five v1 methods` asserts `expectedCount = 25`.
- `quicken_helper/sidecar/dispatcher.py`: module docstring and the `_handlers` attribute docstring.
- `tests/sidecar/test_sidecar_contract.py`: module docstring, `drive_all_methods` docstring, and the docstring of the test that validates every message for all methods.
- `tests/sidecar/test_sidecar_dispatcher.py`: `test_handshake_lists_sorted_d3_methods` docstring.
- `tests/desktop/contracts/protocol-v1.contract.test.ts` and `tests/desktop/shared/ipc/channels.test.ts`: assertions derived from `METHOD_NAMES` length (`METHOD_NAMES.length - 3` allowlist); review after the merge.
- `tests/sidecar/test_sidecar_main.py` (changed by #67 only): check for a method count or handshake method list.

## #67 Surface (merge base to integration tip)

`git diff --name-status <merge base> origin/epic/all-in-one-helper-integration`, product and test paths only (161 files in total; the `.dev/active/0067-category-configuration/` records are omitted here):

- Domain package (added): `quicken_helper/categories/` with `__init__.py`, `binding.py` (`open_category_services`), `content_hash.py`, `data/categories-definition.xml`, `date_rules.py`, `file_store.py`, `model.py`, `parser.py`, `profile.py`, `profile_store.py`, `references.py`, `validator.py`, `version_repository.py`, `versions.py`, `working_copy.py`.
- Sidecar: added `quicken_helper/sidecar/handlers_categories.py` (`CATEGORY_HANDLERS`) and `quicken_helper/sidecar/payloads_categories.py`; modified `context.py` (`SidecarServices.open_category_services`, `SidecarState.categories`) and `dispatcher.py`.
- Protocol schemas (added): `contracts/sidecar-protocol/v1/methods/categories.definition.reload.schema.json`, `categories.definition.status.schema.json`, `categories.definition.validation.schema.json`, `categories.profile.get.schema.json`, `categories.profile.set.schema.json`, `categories.versions.list.schema.json`, and a request and response example for each under `contracts/sidecar-protocol/v1/examples/`; modified `common.schema.json`.
- Desktop: added `desktop/renderer/settings/` with `DefinitionStatusPanel.tsx`, `FamilyProfileEditor.tsx`, `SettingsView.tsx`, `SettingsViewHost.tsx`, `familyProfileForm.ts`, `settingsApi.ts` (type-only), `settingsApiAdapter.ts`, `settingsState.ts`; modified `desktop/renderer/app.tsx`, `desktop/shared/protocol/v1-methods.ts`, `jest.config.cjs`, `package.json`.
- Python tests: added `tests/categories/` (`categories_support.py` and 15 `test_categories_*.py` files), `tests/sidecar/categories_fakes.py` (`CategoryServicesFactory`), `tests/sidecar/test_sidecar_handlers_categories.py`, `tests/sidecar/test_sidecar_handlers_categories_storage.py`, `tests/sidecar/test_sidecar_payloads_categories.py`; modified `tests/sidecar/sidecar_harness.py`, `test_sidecar_context.py`, `test_sidecar_contract.py`, `test_sidecar_dispatcher.py`, `test_sidecar_main.py`.
- TypeScript tests: added `tests/desktop/renderer/app.settings.test.tsx` and `tests/desktop/renderer/settings/` (`DefinitionStatusPanel.test.tsx`, `FamilyProfileEditor.test.tsx`, `SettingsView.test.tsx`, `SettingsViewHost.test.tsx`, `familyProfileForm.test.ts`, `settings-fixtures.ts`, `settingsApiAdapter.test.ts`, `settingsState.test.ts`); modified `tests/desktop/contracts/package-desktop-entry.contract.test.ts`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`, `tests/desktop/shared/protocol/v1-methods.test.ts`.
- Other: `.claude/agent-memory/atomic-planner/feedback_plan_design_traps.md` (merged cleanly).

## Required Resolution Intent

Keep both features. No side is dropped.

- The #67 `categories.*` methods and the #64 `orders.*` methods are both registered in the dispatcher handler table (`**ORDERS_HANDLERS` and `**CATEGORY_HANDLERS`), and the dispatcher docstrings state the merged count of 31 served methods.
- `quicken_helper/sidecar/context.py` keeps both service factories (`SidecarServices.orders_backend` and `SidecarServices.open_category_services`) with their docstring entries, and both state fields (`SidecarState.orders_backend` with `require_orders` and `drop_orders_backend`, and `SidecarState.categories`).
- The protocol method map (`MethodMap`, `METHOD_NAMES` in `desktop/shared/protocol/v1-methods.ts`) holds both method sets and both groups of payload types; the count assertion in `tests/desktop/shared/protocol/v1-methods.test.ts` is updated to the merged count.
- `contracts/sidecar-protocol/v1/common.schema.json` keeps every `$defs` entry of both sides, each a complete, valid object.
- `desktop/renderer/app.tsx` imports and renders both `OrdersView` and `SettingsViewHost`; its doc comment names the Convert, Merge, Orders, and settings views.
- `jest.config.cjs` keeps both `ordersProductionFiles` and `settingsProductionFiles` and spreads both into `perFileThresholds`.
- The contract and dispatcher tests cover both method sets: `tests/sidecar/test_sidecar_contract.py` (`Session` supplies both `orders_backend` and `open_category_services`; `drive_all_methods` keeps the orders `target` and sends every method of both sets), `tests/sidecar/test_sidecar_dispatcher.py`, `tests/sidecar/sidecar_harness.py` (`D3_METHODS`), and `tests/desktop/contracts/protocol-v1.contract.test.ts` (fixtures of both sides in `methodFixtures`).
- After resolution the sync check of `## Test Cadence (Mandatory)` applies: the phase-gate form with the unit stage over the test selection of the paths the merge changed on either side since the merge base.

Scratch locations, if any, are recorded as `SCRATCH`.
