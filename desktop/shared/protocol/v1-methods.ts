/**
 * Hand-written TypeScript types of the sidecar protocol v1 (epic decision D2). The contract
 * tests under tests/desktop/contracts pin these types to contracts/sidecar-protocol/v1.
 */

import type {
  GroceryAnalysisRunParams,
  GroceryCorrectParams,
  GroceryCorrectResult,
  GroceryDateRange,
  GroceryListsResult,
  GroceryOverridesResult,
  GroceryReportResult,
  GrocerySettingsChanges,
  GrocerySettingsDocument,
  ProbeRunParams,
} from "./v1-grocery";
import {
  REVIEW_METHOD_NAME_RECORD,
  type ReviewMethodMap,
  type SplitMode,
} from "./v1-review";

/** The protocol version the shell sends in `system.handshake`. */
export const PROTOCOL_VERSION = "1.0";

/** D4 error codes of the sidecar protocol. */
export const ErrorCode = {
  parseError: -32700,
  invalidRequest: -32600,
  methodNotFound: -32601,
  invalidParams: -32602,
  internalError: -32603,
  protocolVersionMismatch: -32001,
  invalidState: -32002,
  ioError: -32003,
  inputParseError: -32004,
  taskNotFound: -32005,
  taskCancelled: -32006,
  busy: -32007,
} as const;

/** One of the D4 error codes. */
export type ErrorCodeValue = (typeof ErrorCode)[keyof typeof ErrorCode];

/** The fixed `message` of each D4 error code, as errors.schema.json requires. */
export const ERROR_MESSAGES: ReadonlyMap<ErrorCodeValue, string> = new Map<
  ErrorCodeValue,
  string
>([
  [ErrorCode.parseError, "parse error"],
  [ErrorCode.invalidRequest, "invalid request"],
  [ErrorCode.methodNotFound, "method not found"],
  [ErrorCode.invalidParams, "invalid params"],
  [ErrorCode.internalError, "internal error"],
  [ErrorCode.protocolVersionMismatch, "protocol_version_mismatch"],
  [ErrorCode.invalidState, "invalid_state"],
  [ErrorCode.ioError, "io_error"],
  [ErrorCode.inputParseError, "input_parse_error"],
  [ErrorCode.taskNotFound, "task_not_found"],
  [ErrorCode.taskCancelled, "task_cancelled"],
  [ErrorCode.busy, "busy"],
]);

/** Parameters of a method that takes no arguments. */
export type EmptyParams = Record<string, never>;

/** Result of a long-running method: the identifier of the started task. */
export interface TaskRef {
  readonly task_id: string;
}

/** One split line of a transaction. */
export interface Split {
  readonly category: string;
  readonly memo: string;
  readonly amount: string;
}

/** The cleared flag of a QIF transaction. */
export type ClearedFlag = "*" | "N" | "R" | "?";

/** A transaction row shared by the QIF and Excel sides. */
export interface Transaction {
  readonly index: number;
  readonly date: string | null;
  readonly amount: string;
  readonly payee: string;
  readonly memo: string;
  readonly category: string;
  readonly account: string;
  readonly checknum: string;
  readonly cleared: ClearedFlag;
  readonly splits: readonly Split[];
  readonly split_count: number;
  readonly paired_index: number | null;
}

/** A bank (QIF) transaction row, with an optional reason it did not match. */
export interface BankTransaction extends Transaction {
  readonly nonmatch_reason?: string;
}

/** An Excel transaction row. */
export interface ExcelTransaction extends Transaction {
  readonly txn_id: string;
  readonly rationale: string;
}

/** A bank-to-Excel transaction pair. */
export interface TransactionPair {
  readonly bank_index: number;
  readonly excel_index: number;
}

/** A category row. */
export interface CategoryRow {
  readonly index: number;
  readonly name: string;
  readonly paired_index: number | null;
}

/** An Excel-to-QIF category pair. */
export interface CategoryPair {
  readonly excel_index: number;
  readonly qif_index: number;
}

/** Parameters of `convert.run`. */
export interface ConvertRunParams {
  readonly input_path: string;
  readonly output_path: string;
  readonly output_format?: "csv" | "qif";
  readonly csv_profile?: "default" | "quicken-windows" | "quicken-mac";
  readonly explode_splits?: boolean;
  readonly date_from?: string;
  readonly date_to?: string;
  readonly payee_queries?: readonly string[];
  readonly payee_match_mode?:
    "contains" | "exact" | "startswith" | "endswith" | "glob" | "regex";
  readonly payee_case_sensitive?: boolean;
  readonly payee_combine?: "any" | "all";
  readonly encoding?: string;
  readonly overwrite?: boolean;
}

/** The storage engine named by the settings and the storage status. */
export type StorageEngine = "sqlite" | "postgres";

/** The per-retailer settings of one retailer. */
export interface RetailerSettingsDocument {
  readonly store_password: boolean;
}

/** The prices of one model as decimal strings in USD per million tokens. */
export interface CategorizationPriceEntry {
  readonly input: string;
  readonly cache_write_5m: string;
  readonly cache_write_1h: string;
  readonly cache_read: string;
  readonly output: string;
}

/** The user settings document (`common.schema.json#/$defs/settings`). */
export interface SettingsDocument {
  readonly schema_version: 1;
  readonly storage: {
    readonly engine: StorageEngine;
    readonly sqlite_path: string | null;
    readonly postgres: {
      readonly host: string;
      readonly port: number;
      readonly database: string;
      readonly user: string;
      readonly connect_timeout_seconds: number;
    };
    readonly database_id: string | null;
  };
  readonly orders: { readonly sync_start_date: string };
  readonly retailers: {
    readonly amazon: RetailerSettingsDocument;
    readonly target: RetailerSettingsDocument;
    readonly walmart: RetailerSettingsDocument;
  };
  readonly categorization: {
    readonly model: string | null;
    readonly price_table: Readonly<Record<string, CategorizationPriceEntry>>;
    readonly confidence_threshold: string;
    readonly items_per_request: number;
    readonly max_retries: number;
    readonly request_timeout_seconds: number;
    readonly max_tokens: number;
    readonly effort: "low" | "medium" | "high";
    readonly cache_ttl: "5m" | "1h";
  };
  readonly splits: { readonly mode: SplitMode };
  readonly grocery: GrocerySettingsDocument;
}

/** A partial settings change set: every section and field is optional. */
export interface SettingsChanges {
  readonly schema_version?: 1;
  readonly storage?: {
    readonly engine?: StorageEngine;
    readonly sqlite_path?: string | null;
    readonly postgres?: Partial<SettingsDocument["storage"]["postgres"]>;
    readonly database_id?: string | null;
  };
  readonly orders?: Partial<SettingsDocument["orders"]>;
  readonly retailers?: {
    readonly amazon?: Partial<RetailerSettingsDocument>;
    readonly target?: Partial<RetailerSettingsDocument>;
    readonly walmart?: Partial<RetailerSettingsDocument>;
  };
  readonly categorization?: Partial<SettingsDocument["categorization"]>;
  readonly splits?: Partial<SettingsDocument["splits"]>;
  readonly grocery?: GrocerySettingsChanges;
}

/** Result of `settings.get`. */
export interface SettingsGetResult {
  readonly settings: SettingsDocument;
  readonly source: "file" | "defaults" | "invalid_file";
  readonly errors: readonly {
    readonly field: string;
    readonly reason: string;
  }[];
}

/** Parameters of `settings.update`. */
export interface SettingsUpdateParams {
  readonly changes: SettingsChanges;
}

/** Result of `settings.update`. */
export interface SettingsUpdateResult {
  readonly settings: SettingsDocument;
}

/** Parameters of `storage.status`. */
export interface StorageStatusParams {
  readonly refresh?: boolean;
}

/** Result of `storage.status`. */
export interface StorageStatusResult {
  readonly engine: StorageEngine;
  readonly state:
    | "not_initialized"
    | "ready"
    | "unavailable"
    | "schema_ahead"
    | "identity_mismatch";
  readonly detail: string | null;
  readonly schema_versions: readonly {
    readonly package: string;
    readonly version: number;
  }[];
  readonly credential_store: "available" | "unavailable";
}

/** The derived match status of an order (`orders_match_status`). */
export type OrdersMatchStatus =
  "matched" | "partial" | "review" | "unmatched" | "excluded";

/** The kind of a match target (`orders_target_kind`). */
export type OrdersTargetKind = "charge" | "refund" | "implied";

/** The four fields that identify a match target. */
export interface OrdersTarget {
  readonly retailer: string;
  readonly order_id: string;
  readonly target_kind: OrdersTargetKind;
  readonly target_position: number;
}

/** One order row of `orders.list` (`orders_order_summary`). */
export interface OrdersOrderSummary {
  readonly retailer: string;
  readonly order_id: string;
  readonly order_date: string;
  readonly total: string | null;
  readonly item_count: number;
  readonly match_status: OrdersMatchStatus;
  readonly unverified_checks: readonly string[];
}

/** One item row of an order detail. */
export interface OrdersOrderItem {
  readonly position: number;
  readonly description: string;
  readonly quantity: string;
  readonly unit_price: string | null;
  readonly line_total: string | null;
  readonly item_tax: string | null;
  readonly returned: boolean;
}

/** One charge row of an order detail. */
export interface OrdersOrderCharge {
  readonly position: number;
  readonly amount: string;
  readonly charge_date: string | null;
}

/** One refund row of an order detail. */
export interface OrdersOrderRefund {
  readonly position: number;
  readonly item_position: number;
  readonly amount: string;
  readonly refund_date: string | null;
}

/** A stored match of a target and a transaction (`orders_match_row`). */
export interface OrdersMatchRow extends OrdersTarget {
  readonly transaction_key: string;
  readonly account: string;
  readonly transaction_date: string | null;
  readonly transaction_amount: string;
  readonly status: "auto" | "manual";
}

/** A target that needs review (`orders_review_row`). */
export interface OrdersReviewRow extends OrdersTarget {
  readonly expected_amount: string;
  readonly reason: "ambiguous" | "no_candidate" | "refund_date_unknown";
  readonly candidate_keys: readonly string[];
}

/** A loaded transaction offered for a manual pair (`orders_candidate_transaction`). */
export interface OrdersCandidateTransaction {
  readonly transaction_key: string;
  readonly account: string;
  readonly date: string | null;
  readonly amount: string;
  readonly payee: string;
}

/** The detail of one order (`orders_order_detail`). */
export interface OrdersOrderDetail extends OrdersOrderSummary {
  readonly subtotal: string | null;
  readonly tax: string | null;
  readonly shipping: string | null;
  readonly fees: string | null;
  readonly discounts: string | null;
  readonly charges_complete: boolean;
  readonly items: readonly OrdersOrderItem[];
  readonly charges: readonly OrdersOrderCharge[];
  readonly refunds: readonly OrdersOrderRefund[];
  readonly matches: readonly OrdersMatchRow[];
  readonly reviews: readonly OrdersReviewRow[];
}

/** Result of `orders.match.list`. */
export interface OrdersMatchListResult {
  readonly matches: readonly OrdersMatchRow[];
  readonly reviews: readonly OrdersReviewRow[];
  readonly candidates: readonly OrdersCandidateTransaction[];
}

/** One validation issue of the category definition or the family profile. */
export interface ValidationIssue {
  readonly code: string;
  readonly element_path: string;
  readonly reason: string;
}

/** A validation result (`common.schema.json#/$defs/validation_result`). */
export interface ValidationResultDocument {
  readonly valid: boolean;
  readonly issues: readonly ValidationIssue[];
}

/** A recorded category definition version (no XML text). */
export interface DefinitionVersion {
  readonly content_hash: string;
  readonly recorded_at: string;
  readonly category_count: number;
  readonly group_count: number;
  readonly source: "working_copy" | "shipped_default";
}

/** The active category definition; it may come from the stored history. */
export interface DefinitionVersionActive extends Omit<
  DefinitionVersion,
  "source"
> {
  readonly source: "working_copy" | "history" | "shipped_default";
}

/** The local family profile document (`common.schema.json#/$defs/family_profile`). */
export interface FamilyProfileDocument {
  readonly schema_version: 1;
  readonly children: readonly {
    readonly label: string;
    readonly gender: "female" | "male" | "unspecified";
    readonly birth_date: string;
  }[];
  readonly celebration_dates: readonly {
    readonly month: number;
    readonly day: number;
  }[];
}

/** Result of `categories.definition.status`. */
export interface DefinitionStatusResult {
  readonly active: DefinitionVersionActive;
  readonly working_copy_path: string;
  readonly last_validation: ValidationResultDocument;
}

/** Result of `categories.definition.reload`. */
export interface DefinitionReloadResult {
  readonly accepted: boolean;
  readonly active: DefinitionVersionActive;
  readonly validation: ValidationResultDocument;
}

/** Result of `categories.versions.list`, newest first. */
export interface VersionsListResult {
  readonly versions: readonly DefinitionVersion[];
}

/** Result of `categories.profile.get`. */
export interface ProfileGetResult {
  readonly profile: FamilyProfileDocument;
  readonly validation: ValidationResultDocument;
}

/** Parameters and result of `categories.profile.set`. */
export interface ProfileSetParams {
  readonly profile: FamilyProfileDocument;
}

/** Token counts of categorization requests. */
export interface CategorizeTokenUsage {
  readonly input_tokens: number;
  readonly output_tokens: number;
  readonly cache_creation_input_tokens: number;
  readonly cache_read_input_tokens: number;
}

/** How a categorization run ended. */
export type CategorizeRunStatus =
  | "completed"
  | "cancelled"
  | "api_key_missing"
  | "api_key_rejected"
  | "spend_limit_reached"
  | "service_unavailable"
  | "request_rejected";

/** One item of a `categorize.results.list` result. */
export interface CategorizeItemResult {
  readonly item_ref: string;
  readonly description: string;
  readonly category: string | null;
  readonly source:
    | "manual"
    | "rule"
    | "date_rule"
    | "cache"
    | "llm"
    | "refund_inherited"
    | null;
  readonly confidence: number | null;
  readonly flagged: boolean;
  readonly flag_reason: string | null;
  readonly explanation: string;
  readonly excluded_reason: "transfer" | "income" | null;
}

/** One learned rule of a `categorize.rules.list` result. */
export interface CategorizeRule {
  readonly rule_id: string;
  readonly description_key: string;
  readonly merchant_key: string;
  readonly category: string;
  readonly created_at: string;
}

/** One run of a `categorize.cost.summary` result; `cost` is a decimal string or null. */
export interface CategorizeRunCost {
  readonly run_id: string;
  readonly started_at: string;
  readonly finished_at: string;
  readonly status: CategorizeRunStatus;
  readonly model_id: string;
  readonly usage: CategorizeTokenUsage;
  readonly cost: string | null;
}

/** Result of `categorize.cost.summary`: the newest runs and the totals of every run. */
export interface CategorizeCostSummaryResult {
  readonly runs: readonly CategorizeRunCost[];
  readonly total: CategorizeTokenUsage & {
    readonly cost: string | null;
    readonly unpriced_run_count: number;
  };
}

/** Result object of the `task.finished` notification of `categorize.run`. */
export interface CategorizeRunFinishedResult {
  readonly run_id: string;
  readonly status: CategorizeRunStatus;
  readonly items_total: number;
  readonly decided: Readonly<
    Record<"manual" | "rule" | "date_rule" | "cache" | "llm", number>
  >;
  readonly flagged: number;
  readonly excluded: Readonly<
    Record<"transfer" | "income" | "refund_inherited", number>
  >;
  readonly usage: CategorizeTokenUsage & { readonly cost: string | null };
}

/** Every v1 method name mapped to its parameter and result types (D3). */
export interface MethodMap extends ReviewMethodMap {
  "categories.definition.reload": {
    params: EmptyParams;
    result: DefinitionReloadResult;
  };
  "categories.definition.status": {
    params: EmptyParams;
    result: DefinitionStatusResult;
  };
  "categories.definition.validation": {
    params: EmptyParams;
    result: ValidationResultDocument;
  };
  "categories.profile.get": { params: EmptyParams; result: ProfileGetResult };
  "categories.profile.set": {
    params: ProfileSetParams;
    result: ProfileSetParams;
  };
  "categories.versions.list": {
    params: EmptyParams;
    result: VersionsListResult;
  };
  "categorize.correction.record": {
    params: { readonly item_ref: string; readonly category: string };
    result: {
      readonly correction_id: string;
      readonly rule_id: string;
      readonly category: string;
    };
  };
  "categorize.cost.summary": {
    params: { readonly limit?: number };
    result: CategorizeCostSummaryResult;
  };
  "categorize.results.list": {
    params: { readonly transaction_id: string };
    result: {
      readonly transaction_id: string;
      readonly items: readonly CategorizeItemResult[];
    };
  };
  "categorize.rules.delete": {
    params: { readonly rule_id: string };
    result: { readonly deleted: true };
  };
  "categorize.rules.list": {
    params: EmptyParams;
    result: { readonly rules: readonly CategorizeRule[] };
  };
  "categorize.run": {
    params: { readonly transaction_ids?: readonly string[] };
    result: TaskRef;
  };
  "convert.run": { params: ConvertRunParams; result: TaskRef };
  "grocery.analysis.run": { params: GroceryAnalysisRunParams; result: TaskRef };
  "grocery.lists.correct": {
    params: GroceryCorrectParams;
    result: GroceryCorrectResult;
  };
  "grocery.lists.get": { params: EmptyParams; result: GroceryListsResult };
  "grocery.overrides.status": {
    params: EmptyParams;
    result: GroceryOverridesResult;
  };
  "grocery.report.get": {
    params: GroceryDateRange;
    result: GroceryReportResult;
  };
  "match.categories.list": {
    params: EmptyParams;
    result: {
      readonly qif: readonly CategoryRow[];
      readonly excel: readonly CategoryRow[];
      readonly pairs: readonly CategoryPair[];
    };
  };
  "match.categories.pair": {
    params: { readonly excel_index: number; readonly qif_index: number };
    result: { readonly pairs: readonly CategoryPair[] };
  };
  "match.categories.run": {
    params: { readonly threshold?: number };
    result: TaskRef;
  };
  "match.categories.unpair": {
    params: { readonly excel_index: number };
    result: { readonly pairs: readonly CategoryPair[] };
  };
  "match.transactions.list": {
    params: { readonly include_reasons?: boolean };
    result: {
      readonly bank: readonly BankTransaction[];
      readonly excel: readonly ExcelTransaction[];
      readonly pairs: readonly TransactionPair[];
    };
  };
  "match.transactions.pair": {
    params: { readonly bank_index: number; readonly excel_index: number };
    result: { readonly pairs: readonly TransactionPair[] };
  };
  "match.transactions.run": {
    params: { readonly min_score?: number };
    result: TaskRef;
  };
  "match.transactions.unpair": {
    params: { readonly bank_index?: number; readonly excel_index?: number };
    result: { readonly pairs: readonly TransactionPair[] };
  };
  "orders.amazon.import": {
    params: { readonly path: string };
    result: TaskRef;
  };
  "orders.get": {
    params: { readonly retailer: string; readonly order_id: string };
    result: { readonly order: OrdersOrderDetail };
  };
  "orders.list": {
    params: { readonly match_status?: OrdersMatchStatus };
    result: { readonly orders: readonly OrdersOrderSummary[] };
  };
  "orders.match.list": {
    params: EmptyParams;
    result: OrdersMatchListResult;
  };
  "orders.match.pair": {
    params: OrdersTarget & { readonly transaction_key: string };
    result: { readonly matches: readonly OrdersMatchRow[] };
  };
  "orders.match.run": { params: EmptyParams; result: TaskRef };
  "orders.match.unpair": {
    params: OrdersTarget;
    result: { readonly matches: readonly OrdersMatchRow[] };
  };
  "probe.run": { params: ProbeRunParams; result: TaskRef };
  "session.load_excel": { params: { readonly path: string }; result: TaskRef };
  "session.load_qif": {
    params: { readonly path: string; readonly encoding?: string };
    result: TaskRef;
  };
  "session.save": {
    params: {
      readonly target: "merged_qif" | "normalized_excel";
      readonly output_path: string;
      readonly only_matched?: boolean;
      readonly overwrite?: boolean;
    };
    result: TaskRef;
  };
  "settings.get": { params: EmptyParams; result: SettingsGetResult };
  "settings.update": {
    params: SettingsUpdateParams;
    result: SettingsUpdateResult;
  };
  "storage.status": {
    params: StorageStatusParams;
    result: StorageStatusResult;
  };
  "system.handshake": {
    params: {
      readonly protocol_version: string;
      readonly client_name?: string;
    };
    result: {
      readonly protocol_version: string;
      readonly sidecar_version: string;
      readonly methods: readonly string[];
    };
  };
  "system.ping": { params: EmptyParams; result: { readonly status: "ok" } };
  "system.shutdown": {
    params: EmptyParams;
    result: { readonly status: "shutting_down" };
  };
  "task.cancel": {
    params: { readonly task_id: string };
    result: { readonly task_id: string; readonly cancel_requested: true };
  };
}

/** A v1 method name. */
export type MethodName = keyof MethodMap;

// A record keyed by every method name: the compiler rejects it when a MethodMap key is
// missing or an unknown key is present, so METHOD_NAMES always equals the MethodMap keys.
const methodNameRecord: Readonly<Record<MethodName, true>> = {
  "categories.definition.reload": true,
  "categories.definition.status": true,
  "categories.definition.validation": true,
  "categories.profile.get": true,
  "categories.profile.set": true,
  "categories.versions.list": true,
  "categorize.correction.record": true,
  "categorize.cost.summary": true,
  "categorize.results.list": true,
  "categorize.rules.delete": true,
  "categorize.rules.list": true,
  "categorize.run": true,
  "convert.run": true,
  "grocery.analysis.run": true,
  "grocery.lists.correct": true,
  "grocery.lists.get": true,
  "grocery.overrides.status": true,
  "grocery.report.get": true,
  "match.categories.list": true,
  "match.categories.pair": true,
  "match.categories.run": true,
  "match.categories.unpair": true,
  "match.transactions.list": true,
  "match.transactions.pair": true,
  "match.transactions.run": true,
  "match.transactions.unpair": true,
  "orders.amazon.import": true,
  "orders.get": true,
  "orders.list": true,
  "orders.match.list": true,
  "orders.match.pair": true,
  "orders.match.run": true,
  "orders.match.unpair": true,
  "probe.run": true,
  ...REVIEW_METHOD_NAME_RECORD,
  "session.load_excel": true,
  "session.load_qif": true,
  "session.save": true,
  "settings.get": true,
  "settings.update": true,
  "storage.status": true,
  "system.handshake": true,
  "system.ping": true,
  "system.shutdown": true,
  "task.cancel": true,
};

/**
 * Return true when `name` is a v1 method name.
 *
 * @param name The candidate name.
 * @returns Whether the name is a key of MethodMap.
 */
export function isMethodName(name: string): name is MethodName {
  return Object.hasOwn(methodNameRecord, name);
}

/** Every v1 method name, in MethodMap order. */
export const METHOD_NAMES: readonly MethodName[] =
  Object.keys(methodNameRecord).filter(isMethodName);

/** The error object carried by a failed `task.finished` notification. */
export interface TaskError {
  readonly code: number;
  readonly message: string;
  readonly data?: unknown;
}

/** Parameters of `task.finished`: a result on success, an error otherwise. */
export type TaskFinishedParams =
  | {
      readonly task_id: string;
      readonly outcome: "succeeded";
      readonly result: Readonly<Record<string, unknown>>;
    }
  | {
      readonly task_id: string;
      readonly outcome: "failed" | "cancelled";
      readonly error: TaskError;
    };

/** Every v1 notification name mapped to its parameter type. */
export interface NotificationMap {
  "task.progress": {
    readonly task_id: string;
    readonly fraction: number | null;
    readonly message: string;
  };
  "task.finished": TaskFinishedParams;
}

/** A v1 notification name. */
export type NotificationName = keyof NotificationMap;
