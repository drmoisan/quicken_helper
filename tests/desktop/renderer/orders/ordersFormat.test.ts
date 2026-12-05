import type { OrdersOrderSummary } from "../../../../desktop/shared/protocol/v1-methods";
import {
  amountText,
  dateText,
  matchStatusText,
  MISSING_DATE_TEXT,
  OMITTED_AMOUNT_TEXT,
  orderRowCells,
} from "../../../../desktop/renderer/orders/ordersFormat";

const summary: OrdersOrderSummary = {
  retailer: "example-retailer",
  order_id: "SYN-ORDER-0001",
  order_date: "2025-03-02",
  total: "40.00",
  item_count: 1,
  match_status: "partial",
  unverified_checks: [],
};

describe("orders format", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("formats a known amount and the omitted-value text", () => {
    // Act
    const known = amountText("40.00");
    const omitted = amountText(null);

    // Assert
    expect(known).toBe("40.00");
    expect(omitted).toBe(OMITTED_AMOUNT_TEXT);
  });

  it("formats a known date and the missing-date text", () => {
    // Act
    const known = dateText("2025-03-04");
    const missing = dateText(null);

    // Assert
    expect(known).toBe("2025-03-04");
    expect(missing).toBe(MISSING_DATE_TEXT);
  });

  it("maps each match status to its text", () => {
    // Arrange
    const statuses = [
      "matched",
      "partial",
      "review",
      "unmatched",
      "excluded",
    ] as const;

    // Act
    const texts = statuses.map(matchStatusText);

    // Assert
    expect(texts).toEqual([
      "Matched",
      "Partially matched",
      "Needs review",
      "Unmatched",
      "Before sync start",
    ]);
    expect(new Set(texts).size).toBe(statuses.length);
  });

  it("builds row cells in column order", () => {
    // Act
    const cells = orderRowCells(summary);

    // Assert
    expect(cells).toEqual([
      "2025-03-02",
      "example-retailer",
      "SYN-ORDER-0001",
      "40.00",
      "Partially matched",
    ]);
  });
});
