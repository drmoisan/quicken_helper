/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, screen, within } from "@testing-library/react";
import { createElement, type ReactElement } from "react";

import type {
  OrderSourceEntry,
  OrderSourcePanelProps,
} from "../../../../desktop/renderer/orders/sources";
import {
  clickButton,
  createFakeMergeApi,
  regionLines,
  selectRow,
  settle,
  tableRows,
} from "../merge/fakeMergeApi";
import {
  detail,
  emptyMatchList,
  queueLists,
  renderOrders,
  summary,
} from "./ordersViewFixtures";

// The pair and unpair tests of the review list are in OrdersView.pairing.test.tsx.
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

  it("shows unit price and item tax on each item line", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api, [summary("SYN-ORDER-0001", "matched")]);
    await renderOrders(api);
    const [firstItem] = detail.items;
    api.respond("orders.get", {
      order: {
        ...detail,
        items: [{ ...firstItem, unit_price: "12.34", item_tax: "0.99" }],
      },
    });

    // Act
    selectRow("Order list", 0);
    await settle();

    // Assert
    const items = screen.getByRole("list", { name: "Items" });
    expect(
      within(items).getByText("unit price 12.34, item tax 0.99"),
    ).toBeInTheDocument();
    expect(
      within(items).getByText("Synthetic widget: 1 for 40.00"),
    ).toBeInTheDocument();
  });

  it("shows Not stated for a null unit price and item tax", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api, [summary("SYN-ORDER-0001", "matched")]);
    await renderOrders(api);
    const [firstItem] = detail.items;
    api.respond("orders.get", {
      order: {
        ...detail,
        items: [{ ...firstItem, unit_price: null, item_tax: null }],
      },
    });

    // Act
    selectRow("Order list", 0);
    await settle();

    // Assert
    const items = screen.getByRole("list", { name: "Items" });
    expect(
      within(items).getByText("unit price Not stated, item tax Not stated"),
    ).toBeInTheDocument();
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

  it("renders the empty-registry text for an empty source list", async () => {
    // Arrange
    const api = createFakeMergeApi();
    queueLists(api);

    // Act
    await renderOrders(api, []);

    // Assert
    expect(
      within(screen.getByRole("region", { name: "Sources" })).getByText(
        "No order sources are registered.",
      ),
    ).toBeVisible();
  });
});
