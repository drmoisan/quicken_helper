import type {
  OrdersMatchListResult,
  OrdersOrderDetail,
  OrdersOrderSummary,
} from "../../../../desktop/shared/protocol/v1-methods";
import {
  initialOrdersState,
  ordersReducer,
  type OrdersAction,
  type OrdersState,
} from "../../../../desktop/renderer/orders/ordersReducer";

/** Apply actions in order to the initial state, or to `start` when given. */
function reduce(
  actions: readonly OrdersAction[],
  start: OrdersState = initialOrdersState,
): OrdersState {
  return actions.reduce(ordersReducer, start);
}

const summary: OrdersOrderSummary = {
  retailer: "example-retailer",
  order_id: "SYN-ORDER-0001",
  order_date: "2025-03-02",
  total: "40.00",
  item_count: 1,
  match_status: "unmatched",
  unverified_checks: [],
};

const detail: OrdersOrderDetail = {
  ...summary,
  subtotal: null,
  tax: null,
  shipping: null,
  fees: null,
  discounts: null,
  charges_complete: true,
  items: [],
  charges: [{ position: 0, amount: "40.00", charge_date: null }],
  refunds: [],
  matches: [],
  reviews: [],
};

const target = {
  retailer: "example-retailer",
  order_id: "SYN-ORDER-0001",
  target_kind: "charge",
  target_position: 0,
} as const;

const matchList: OrdersMatchListResult = {
  matches: [],
  reviews: [
    {
      ...target,
      expected_amount: "40.00",
      reason: "no_candidate",
      candidate_keys: [],
    },
  ],
  candidates: [
    {
      transaction_key: "ab".repeat(32),
      account: "Checking",
      date: "2025-03-04",
      amount: "-40.00",
      payee: "Synthetic Store",
    },
  ],
};

describe("ordersReducer", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("stores the loaded order list", () => {
    // Act
    const state = reduce([{ type: "listLoaded", orders: [summary] }]);

    // Assert
    expect(state.orders).toEqual([summary]);
  });

  it("selects a row and stores its detail", () => {
    // Arrange
    const selected = reduce([
      { type: "listLoaded", orders: [summary] },
      { type: "rowSelected", position: 0 },
    ]);

    // Act
    const state = reduce([{ type: "detailLoaded", detail }], selected);

    // Assert
    expect(selected.selectedPosition).toBe(0);
    expect(selected.detail).toBeNull();
    expect(state.detail).toEqual(detail);
  });

  it("tracks task start and finish", () => {
    // Act
    const started = reduce([{ type: "taskStarted" }]);
    const ended = reduce([{ type: "taskEnded" }], started);

    // Assert
    expect(started.running).toBe(true);
    expect(ended.running).toBe(false);
  });

  it("stores review rows and candidates", () => {
    // Act
    const state = reduce([{ type: "matchListLoaded", list: matchList }]);

    // Assert
    expect(state.matchList?.reviews).toEqual(matchList.reviews);
    expect(state.matchList?.candidates).toEqual(matchList.candidates);
  });

  it("a cancelled task shows Cancelled. without an alert", () => {
    // Arrange
    const failedBefore = reduce([
      {
        type: "failed",
        error: { code: -32603, message: "internal error" },
      },
    ]);

    // Act
    const state = reduce(
      [
        {
          type: "failed",
          error: { code: -32006, message: "task_cancelled" },
        },
      ],
      failedBefore,
    );

    // Assert
    expect(state.statusLines).toEqual(["Cancelled."]);
    expect(state.alert).toBeNull();
  });

  it("a failed task sets the alert", () => {
    // Act
    const state = reduce([
      {
        type: "failed",
        error: { code: -32603, message: "internal error" },
      },
    ]);

    // Assert
    expect(state.alert?.severity).toBe("error");
    expect(state.alert?.text).toContain("-32603");
  });

  it("a not-found error while cancelling changes nothing", () => {
    // Arrange
    const before = reduce([{ type: "listLoaded", orders: [summary] }]);

    // Act
    const state = reduce(
      [
        {
          type: "failed",
          error: { code: -32005, message: "task_not_found" },
          cancelling: true,
        },
      ],
      before,
    );

    // Assert
    expect(state).toBe(before);
  });
});
