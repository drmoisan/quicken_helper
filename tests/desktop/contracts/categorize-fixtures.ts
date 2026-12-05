import type {
  CategorizeTokenUsage,
  MethodMap,
} from "../../../desktop/shared/protocol/v1-methods";

// Typed fixtures of the six `categorize.*` methods for the protocol contract test. They are
// in their own module to keep the contract test file below the next file-size tier. Every
// value is synthetic.

/** A `categorize.*` method name. */
export type CategorizeMethod = Extract<keyof MethodMap, `categorize.${string}`>;

const itemRef = "example-retailer:SYN-ORDER-0001:item:0";
const category = "Example Group: Example Category";

const usage: CategorizeTokenUsage = {
  input_tokens: 1200,
  output_tokens: 300,
  cache_creation_input_tokens: 0,
  cache_read_input_tokens: 800,
};

/** One typed params and result fixture per `categorize.*` method. */
export const categorizeMethodFixtures: {
  readonly [M in CategorizeMethod]: {
    readonly params: MethodMap[M]["params"];
    readonly result: MethodMap[M]["result"];
  };
} = {
  "categorize.correction.record": {
    params: { item_ref: itemRef, category },
    result: {
      correction_id: "correction-0001",
      rule_id: "rule-0001",
      category,
    },
  },
  "categorize.cost.summary": {
    params: { limit: 20 },
    result: {
      runs: [
        {
          run_id: "run-0002",
          started_at: "2026-01-02T04:04:05+00:00",
          finished_at: "2026-01-02T04:05:05+00:00",
          status: "api_key_missing",
          model_id: "synthetic-unpriced-model",
          usage,
          cost: null,
        },
        {
          run_id: "run-0001",
          started_at: "2026-01-02T03:04:05.123456+00:00",
          finished_at: "2026-01-02T03:05:05+00:00",
          status: "completed",
          model_id: "synthetic-model-1",
          usage,
          cost: "0.021760000000000001",
        },
      ],
      total: {
        ...usage,
        cost: "0.021760000000000001",
        unpriced_run_count: 1,
      },
    },
  },
  "categorize.results.list": {
    params: { transaction_id: "ab".repeat(32) },
    result: {
      transaction_id: "ab".repeat(32),
      items: [
        {
          item_ref: itemRef,
          description: "Synthetic widget",
          category,
          source: "llm",
          confidence: 0.92,
          flagged: false,
          flag_reason: null,
          explanation: "Synthetic explanation",
          excluded_reason: null,
        },
        {
          item_ref: "example-retailer:SYN-ORDER-0002:item:0",
          description: "Synthetic transfer item",
          category: null,
          source: null,
          confidence: null,
          flagged: false,
          flag_reason: null,
          explanation: "",
          excluded_reason: "transfer",
        },
      ],
    },
  },
  "categorize.rules.delete": {
    params: { rule_id: "rule-0001" },
    result: { deleted: true },
  },
  "categorize.rules.list": {
    params: {},
    result: {
      rules: [
        {
          rule_id: "rule-0001",
          description_key: "synthetic widget",
          merchant_key: "example-retailer",
          category,
          created_at: "2026-01-02T03:04:05+00:00",
        },
      ],
    },
  },
  "categorize.run": {
    params: { transaction_ids: ["ab".repeat(32)] },
    result: { task_id: "task-8" },
  },
};
