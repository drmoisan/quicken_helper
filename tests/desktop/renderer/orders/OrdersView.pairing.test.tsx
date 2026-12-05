/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup, screen } from "@testing-library/react";

import { clickButton, createFakeMergeApi } from "../merge/fakeMergeApi";
import {
  KEY_B,
  KEY_C,
  candidate,
  pairButtonNames,
  queueLists,
  renderOrders,
  review,
  reviewList,
  target,
} from "./ordersViewFixtures";

describe("OrdersView pairing", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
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
});
