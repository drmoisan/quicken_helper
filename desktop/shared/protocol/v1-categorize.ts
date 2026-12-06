/**
 * Hand-written TypeScript types of the sidecar protocol v1 methods `categorize.*` (issue 66).
 * `v1-methods.ts` re-exports them, so callers import them from there; the contract tests
 * under tests/desktop/contracts pin them to contracts/sidecar-protocol/v1.
 */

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
