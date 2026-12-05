import type { InvokeOutcome } from "../../../../desktop/shared/ipc/bridge-api";
import type {
  CategorizeCostSummaryResult,
  CategorizeRule,
} from "../../../../desktop/shared/protocol/v1-methods";
import type { CategorizeApi } from "../../../../desktop/renderer/categorize/categorizeApi";

// Synthetic fixtures and a fake port for the Categorize view tests.

/** A learned rule of the synthetic retailer. */
export const widgetRule: CategorizeRule = {
  rule_id: "rule-0001",
  description_key: "synthetic widget",
  merchant_key: "example-retailer",
  category: "Example Group: Example Category",
  created_at: "2026-01-02T03:04:05+00:00",
};

/** A second learned rule. */
export const gadgetRule: CategorizeRule = {
  rule_id: "rule-0002",
  description_key: "synthetic gadget",
  merchant_key: "example-retailer",
  category: "Example Group: Other Category",
  created_at: "2026-01-03T03:04:05+00:00",
};

// The total has more significant digits than a binary float holds exactly.
export const preciseCost = "12345678901234567890.123456789012345678";

/** A summary with one priced and one unpriced run. */
export const costSummary: CategorizeCostSummaryResult = {
  runs: [
    {
      run_id: "run-0002",
      started_at: "2026-01-02T04:04:05+00:00",
      finished_at: "2026-01-02T04:05:05+00:00",
      status: "completed",
      model_id: "synthetic-unpriced-model",
      usage: {
        input_tokens: 700,
        output_tokens: 90,
        cache_creation_input_tokens: 0,
        cache_read_input_tokens: 0,
      },
      cost: null,
    },
    {
      run_id: "run-0001",
      started_at: "2026-01-02T03:04:05+00:00",
      finished_at: "2026-01-02T03:05:05+00:00",
      status: "completed",
      model_id: "synthetic-model-1",
      usage: {
        input_tokens: 1200,
        output_tokens: 300,
        cache_creation_input_tokens: 0,
        cache_read_input_tokens: 800,
      },
      cost: "0.021760",
    },
  ],
  total: {
    input_tokens: 1900,
    output_tokens: 390,
    cache_creation_input_tokens: 0,
    cache_read_input_tokens: 800,
    cost: preciseCost,
    unpriced_run_count: 1,
  },
};

/** A failed outcome with the given message. */
export function failed(message: string): InvokeOutcome<never> {
  return { ok: false, error: { code: -32002, message } };
}

/** A Categorize port whose three methods are Jest mocks with successful defaults. */
export function createFakeCategorizeApi(): jest.Mocked<CategorizeApi> {
  return {
    listRules: jest.fn<ReturnType<CategorizeApi["listRules"]>, []>(() =>
      Promise.resolve({ ok: true, result: [widgetRule, gadgetRule] }),
    ),
    deleteRule: jest.fn<ReturnType<CategorizeApi["deleteRule"]>, [string]>(() =>
      Promise.resolve({ ok: true, result: true }),
    ),
    costSummary: jest.fn<ReturnType<CategorizeApi["costSummary"]>, []>(() =>
      Promise.resolve({ ok: true, result: costSummary }),
    ),
  };
}
