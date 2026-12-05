/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, screen, within } from "@testing-library/react";
import { createElement, type ReactElement } from "react";

import type {
  OrdersMatchListResult,
  OrdersOrderDetail,
  OrdersOrderSummary,
  OrdersReviewRow,
} from "../../../../desktop/shared/protocol/v1-methods";
import { OrdersView } from "../../../../desktop/renderer/orders/OrdersView";
import type {
  OrderSourceEntry,
  OrderSourcePanelProps,
} from "../../../../desktop/renderer/orders/sources";
import {
  clickButton,
  createFakeMergeApi,
  regionLines,
  renderWithApi,
  selectRow,
  settle,
  tableRows,
  type FakeMergeApi,
} from "../merge/fakeMergeApi";

const KEY_A = "ab".repeat(32);
const KEY_B = "cd".repeat(32);
const KEY_C = "ef".repeat(32);

/** Build an order summary for order `orderId` with match status `status`. */
function summary(
  orderId: string,
  status: OrdersOrderSummary["match_status"],
): OrdersOrderSummary {
  return {
    retailer: "example-retailer",
    order_id: orderId,
    order_date: "2025-03-02",
    total: "40.00",
    item_count: 1,
    match_status: status,
    unverified_checks: [],
  };
}

const target = {
  retailer: "example-retailer",
  order_id: "SYN-ORDER-0001",
  target_kind: "charge",
  target_position: 0,
} as const;

const match = {
  ...target,
  transaction_key: KEY_A,
  account: "Card",
  transaction_date: "2025-03-04",
  transaction_amount: "-40.00",
  status: "manual",
} as const;

const detail: OrdersOrderDetail = {
  ...summary("SYN-ORDER-0001", "matched"),
  subtotal: "40.00",
  tax: null,
  shipping: null,
  fees: null,
  discounts: null,
  charges_complete: true,
  items: [
    {
      position: 0,
      description: "Synthetic widget",
      quantity: "1",
      unit_price: "40.00",
      line_total: "40.00",
      item_tax: null,
      returned: true,
    },
  ],
  charges: [{ position: 0, amount: "40.00", charge_date: null }],
  refunds: [
    {
      position: 0,
      item_position: 0,
      amount: "40.00",
      refund_date: "2025-03-10",
    },
  ],
  matches: [match],
  reviews: [],
};

/** Build a review of `kind` 0 of order SYN-ORDER-0002 expecting `amount`. */
function review(
  kind: OrdersReviewRow["target_kind"],
  amount: string,
): OrdersReviewRow {
  return {
    retailer: "example-retailer",
    order_id: "SYN-ORDER-0002",
    target_kind: kind,
    target_position: 0,
    expected_amount: amount,
    reason: "no_candidate",
    candidate_keys: [],
  };
}

/** Build a candidate transaction with key `key`, payee `payee`, and `amount`. */
function candidate(key: string, payee: string, amount: string) {
  return {
    transaction_key: key,
    account: "Checking",
    date: null,
    amount,
    payee,
  };
}

const emptyMatchList: OrdersMatchListResult = {
  matches: [],
  reviews: [],
  candidates: [],
};

const reviewList: OrdersMatchListResult = {
  matches: [match],
  reviews: [review("charge", "20.00")],
  candidates: [
    candidate(KEY_B, "Synthetic Store", "-20.00"),
    candidate(KEY_C, "Other Store", "-30.00"),
  ],
};

/** Queue one `orders.list` and one `orders.match.list` answer. */
function queueLists(
  api: FakeMergeApi,
  orders: readonly OrdersOrderSummary[] = [],
  matchList: OrdersMatchListResult = emptyMatchList,
): void {
  api.respond("orders.list", { orders });
  api.respond("orders.match.list", matchList);
}

/** Render OrdersView over `api` (with injected `sources` when given) and settle. */
async function renderOrders(
  api: FakeMergeApi,
  sources?: readonly OrderSourceEntry[],
): Promise<void> {
  renderWithApi(
    api,
    sources === undefined
      ? createElement(OrdersView)
      : createElement(OrdersView, { sources }),
  );
  await settle();
}

/** The accessible names of the Pair buttons. */
function pairButtonNames(): string[] {
  return screen
    .queryAllByRole("button", { name: /^Pair / })
    .map((button) => button.textContent);
}

describe("OrdersView", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("lists orders with match status on mount", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api, [
      summary("SYN-ORDER-0001", "matched"),
      summary("SYN-ORDER-0002", "review"),
    ]);

    // Act
    await renderOrders(api);

    // Assert
    expect(tableRows("Order list")).toEqual([
      ["2025-03-02", "example-retailer", "SYN-ORDER-0001", "40.00", "Matched"],
      [
        "2025-03-02",
        "example-retailer",
        "SYN-ORDER-0002",
        "40.00",
        "Needs review",
      ],
    ]);
  });

  it("does not list orders before the sidecar is ready", async () => {
    // Arrange
    const api = createFakeMergeApi({ status: null });

    // Act
    await renderOrders(api);

    // Assert
    expect(api.calls).toEqual([]);
    expect(screen.getByRole("button", { name: "Run matching" })).toBeDisabled();
  });

  it("shows the detail pane from orders.get for the selected row", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api, [summary("SYN-ORDER-0001", "matched")]);
    await renderOrders(api);
    api.respond("orders.get", { order: detail });

    // Act
    selectRow("Order list", 0);
    await settle();

    // Assert
    expect(api.paramsOf("orders.get")).toEqual([
      { retailer: "example-retailer", order_id: "SYN-ORDER-0001" },
    ]);
    const pane = screen.getByRole("region", { name: "Order detail" });
    expect(within(pane).getByRole("list", { name: "Items" })).toHaveTextContent(
      "Synthetic widget: 1 for 40.00",
    );
    expect(
      within(pane).getByRole("list", { name: "Charges" }),
    ).toHaveTextContent("40.00 on no date");
    expect(
      within(pane).getByRole("list", { name: "Refunds" }),
    ).toHaveTextContent("40.00 for item 0 on 2025-03-10");
    expect(within(pane).getByRole("list", { name: "Pairs" })).toHaveTextContent(
      "SYN-ORDER-0001 charge 0: -40.00 on 2025-03-04 (Card, manual)",
    );
  });

  it("run matching starts orders.match.run and refreshes the list on task.finished", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api);
    await renderOrders(api);
    const taskId = api.task("orders.match.run");
    queueLists(api);

    // Act
    await clickButton("Run matching");
    act(() => {
      api.finish(taskId, {
        outcome: "succeeded",
        result: { matched_count: 1 },
      });
    });
    await settle();

    // Assert
    expect(api.paramsOf("orders.match.run")).toEqual([{}]);
    expect(api.paramsOf("orders.list")).toHaveLength(2);
  });

  it("run matching shows task progress and its message", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api);
    await renderOrders(api);
    const taskId = api.task("orders.match.run");
    await clickButton("Run matching");
    const region = screen.getByRole("region", { name: "Orders status" });

    // Act
    act(() => {
      api.progress(taskId, 0.5, "Matching orders");
    });
    // The same progressbar element is updated in place, so read its value now.
    const determinateValue = within(region)
      .getByRole("progressbar", { name: "Task progress" })
      .getAttribute("aria-valuenow");
    const shownMessage = within(region).getByText("Matching orders");
    act(() => {
      api.progress(taskId, null, "Matching orders");
    });

    // Assert
    expect(determinateValue).toBe("50");
    expect(shownMessage).toBeVisible();
    expect(
      within(region).getByRole("progressbar", { name: "Task progress" }),
    ).not.toHaveAttribute("aria-valuenow");
  });

  it("cancel during run matching sends task.cancel and shows Cancelled.", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api);
    await renderOrders(api);
    const taskId = api.task("orders.match.run");
    await clickButton("Run matching");
    api.respond("task.cancel", { task_id: taskId, cancel_requested: true });

    // Act
    await clickButton("Cancel");
    act(() => {
      api.finish(taskId, {
        outcome: "cancelled",
        error: { code: -32006, message: "task_cancelled" },
      });
    });
    await settle();

    // Assert
    expect(api.paramsOf("task.cancel")).toEqual([{ task_id: taskId }]);
    expect(screen.queryByRole("progressbar")).toBeNull();
    expect(regionLines("Orders status")).toEqual(["Cancelled."]);
    expect(screen.getByRole("button", { name: "Run matching" })).toBeEnabled();
    expect(api.paramsOf("orders.list")).toHaveLength(1);
  });

  it("a failed cancel request shows its alert", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api);
    await renderOrders(api);
    const taskId = api.task("orders.match.run");
    await clickButton("Run matching");
    api.fail("task.cancel", { code: -32603, message: "internal error" });

    // Act
    await clickButton("Cancel");

    // Assert
    const region = screen.getByRole("region", { name: "Orders status" });
    expect(within(region).getByRole("alert")).toHaveTextContent("-32603");
    expect(within(region).getByRole("progressbar")).toBeVisible();
    expect(api.paramsOf("task.cancel")).toEqual([{ task_id: taskId }]);
  });

  it("run matching is disabled while a task runs", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api);
    await renderOrders(api);
    api.task("orders.match.run");

    // Act
    await clickButton("Run matching");

    // Assert
    expect(screen.getByRole("button", { name: "Run matching" })).toBeDisabled();
  });

  it("a failed list call shows its alert", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.fail("orders.list", { code: -32603, message: "internal error" });
    api.respond("orders.match.list", emptyMatchList);

    // Act
    await renderOrders(api);

    // Assert
    const region = screen.getByRole("region", { name: "Orders status" });
    expect(within(region).getByRole("alert")).toHaveTextContent("-32603");
  });

  it("pair offers only candidates with an equal amount", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api, [], reviewList);

    // Act
    await renderOrders(api);

    // Assert
    expect(pairButtonNames()).toEqual([
      "Pair SYN-ORDER-0002 charge 0 with Synthetic Store -20.00 on no date",
    ]);
  });

  it("pair offers a credit of the expected amount for a refund", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api, [], {
      matches: [],
      reviews: [review("refund", "20.00")],
      candidates: [
        candidate(KEY_B, "Synthetic Store", "-20.00"),
        candidate(KEY_C, "Synthetic Store", "20.00"),
      ],
    });

    // Act
    await renderOrders(api);

    // Assert
    expect(pairButtonNames()).toEqual([
      "Pair SYN-ORDER-0002 refund 0 with Synthetic Store 20.00 on no date",
    ]);
  });

  it("pair sends orders.match.pair and refreshes", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api, [], reviewList);
    await renderOrders(api);
    api.respond("orders.match.pair", { matches: [] });
    queueLists(api);

    // Act
    await clickButton(
      "Pair SYN-ORDER-0002 charge 0 with Synthetic Store -20.00 on no date",
    );

    // Assert
    expect(api.paramsOf("orders.match.pair")).toEqual([
      {
        retailer: "example-retailer",
        order_id: "SYN-ORDER-0002",
        target_kind: "charge",
        target_position: 0,
        transaction_key: KEY_B,
      },
    ]);
    expect(api.paramsOf("orders.match.list")).toHaveLength(2);
    expect(api.paramsOf("orders.list")).toHaveLength(2);
  });

  it("unpair sends orders.match.unpair and refreshes", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api, [], reviewList);
    await renderOrders(api);
    api.respond("orders.match.unpair", { matches: [] });
    queueLists(api);

    // Act
    await clickButton("Unpair SYN-ORDER-0001 charge 0");

    // Assert
    expect(api.paramsOf("orders.match.unpair")).toEqual([target]);
    expect(api.paramsOf("orders.match.list")).toHaveLength(2);
    expect(api.paramsOf("orders.list")).toHaveLength(2);
  });

  it("refused pair and unpair calls show an alert and refresh nothing", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api, [], reviewList);
    await renderOrders(api);
    const refused = { code: -32002, message: "invalid_state" } as const;
    api.fail("orders.match.unpair", refused);
    api.fail("orders.match.pair", refused);

    // Act
    await clickButton("Unpair SYN-ORDER-0001 charge 0");
    await clickButton(
      "Pair SYN-ORDER-0002 charge 0 with Synthetic Store -20.00 on no date",
    );

    // Assert
    expect(screen.getByRole("alert")).toHaveTextContent("No session loaded.");
    expect(api.paramsOf("orders.match.pair")).toHaveLength(1);
    expect(api.paramsOf("orders.list")).toHaveLength(1);
  });

  it("renders one panel per injected source and refreshes on onImported", async () => {
    // Arrange
    const imported: (() => void)[] = [];
    // Each panel records its onImported callback and renders one paragraph.
    const panel = (text: string) =>
      function SourcePanel({
        onImported,
      }: OrderSourcePanelProps): ReactElement {
        imported.push(onImported);
        return createElement("p", null, text);
      };
    const sources: OrderSourceEntry[] = [
      { id: "first-source", label: "First", Panel: panel("First panel") },
      { id: "second-source", label: "Second", Panel: panel("Second panel") },
    ];
    const api = createFakeMergeApi();
    queueLists(api);
    await renderOrders(api, sources);
    queueLists(api);

    // Act
    act(() => {
      imported.at(-1)?.();
    });
    await settle();

    // Assert
    const region = screen.getByRole("region", { name: "Sources" });
    expect(within(region).getByText("First panel")).toBeVisible();
    expect(within(region).getByText("Second panel")).toBeVisible();
    expect(api.paramsOf("orders.list")).toHaveLength(2);
  });

  it("renders the empty-registry text for the shipped list", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api);

    // Act
    await renderOrders(api);

    // Assert
    expect(
      within(screen.getByRole("region", { name: "Sources" })).getByText(
        "No order sources are registered.",
      ),
    ).toBeVisible();
  });
});
