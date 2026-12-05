import { createCategorizeApi } from "../../../../desktop/renderer/categorize/categorizeApi";
import type { CategorizeCostSummaryResult } from "../../../../desktop/shared/protocol/v1-methods";
import { FakeQuickenHelperApi } from "../../support/fake-quicken-helper-api";

const rule = {
  rule_id: "rule-0001",
  description_key: "synthetic widget",
  merchant_key: "example-retailer",
  category: "Example Group: Example Category",
  created_at: "2026-01-02T03:04:05+00:00",
};

const summary: CategorizeCostSummaryResult = {
  runs: [],
  total: {
    input_tokens: 0,
    output_tokens: 0,
    cache_creation_input_tokens: 0,
    cache_read_input_tokens: 0,
    cost: "0",
    unpriced_run_count: 0,
  },
};

describe("createCategorizeApi", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("listRules calls categorize.rules.list and unwraps the rules", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    bridge.invoke.mockResolvedValue({ ok: true, result: { rules: [rule] } });
    const api = createCategorizeApi(bridge);

    // Act
    const outcome = await api.listRules();

    // Assert
    expect(bridge.invoke.mock.calls).toEqual([["categorize.rules.list", {}]]);
    expect(outcome).toEqual({ ok: true, result: [rule] });
  });

  it("deleteRule calls categorize.rules.delete with the rule identifier", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    bridge.invoke.mockResolvedValue({ ok: true, result: { deleted: true } });
    const api = createCategorizeApi(bridge);

    // Act
    const outcome = await api.deleteRule("rule-0001");

    // Assert
    expect(bridge.invoke.mock.calls).toEqual([
      ["categorize.rules.delete", { rule_id: "rule-0001" }],
    ]);
    expect(outcome).toEqual({ ok: true, result: true });
  });

  it("costSummary calls categorize.cost.summary and returns its result", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    bridge.invoke.mockResolvedValue({ ok: true, result: summary });
    const api = createCategorizeApi(bridge);

    // Act
    const outcome = await api.costSummary();

    // Assert
    expect(bridge.invoke.mock.calls).toEqual([["categorize.cost.summary", {}]]);
    expect(outcome).toEqual({ ok: true, result: summary });
  });

  it("passes a failed outcome through each method", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    const failure = {
      ok: false as const,
      error: { code: -32002, message: "invalid_state" },
    };
    bridge.invoke.mockResolvedValue(failure);
    const api = createCategorizeApi(bridge);

    // Act
    const outcomes = [
      await api.listRules(),
      await api.deleteRule("rule-0001"),
      await api.costSummary(),
    ];

    // Assert
    expect(outcomes).toEqual([failure, failure, failure]);
  });

  it("maps a rejected invocation to internal error -32603", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    bridge.invoke.mockRejectedValue(new Error("bridge closed"));
    const api = createCategorizeApi(bridge);

    // Act
    const outcome = await api.listRules();

    // Assert
    expect(outcome).toEqual({
      ok: false,
      error: {
        code: -32603,
        message: "The categorization request could not be sent.",
      },
    });
  });

  it("registers no status or notification listener", () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();

    // Act
    createCategorizeApi(bridge);

    // Assert
    expect(bridge.statusListeners.size).toBe(0);
    expect(bridge.notificationListeners.size).toBe(0);
  });
});
