import type {
  OrdersMatchStatus,
  OrdersOrderSummary,
} from "../../shared/protocol/v1-methods";

/** The text shown for an amount the retailer did not state. */
export const OMITTED_AMOUNT_TEXT = "Not stated";

/**
 * Return the display text of an amount, or the omitted-value text for null.
 *
 * @param amount The decimal amount text, or null.
 * @returns The display text.
 */
export function amountText(amount: string | null): string {
  return amount ?? OMITTED_AMOUNT_TEXT;
}

/** The text shown for a transaction, charge, or refund without a date. */
export const MISSING_DATE_TEXT = "no date";

/**
 * Return the display text of an ISO date, or the missing-date text for null.
 *
 * @param date The ISO date text, or null.
 * @returns The display text.
 */
export function dateText(date: string | null): string {
  return date ?? MISSING_DATE_TEXT;
}

/**
 * Return the display text of an order match status.
 *
 * @param status The match status.
 * @returns The status text.
 */
export function matchStatusText(status: OrdersMatchStatus): string {
  // One case per status; the compiler checks that the switch is exhaustive.
  switch (status) {
    case "matched":
      return "Matched";
    case "partial":
      return "Partially matched";
    case "review":
      return "Needs review";
    case "unmatched":
      return "Unmatched";
    case "excluded":
      return "Before sync start";
  }
}

/**
 * Return the cells of one order row: order date, retailer, order identifier, total, and
 * match status.
 *
 * @param order The order summary.
 * @returns The cell texts in column order.
 */
export function orderRowCells(order: OrdersOrderSummary): readonly string[] {
  return [
    order.order_date,
    order.retailer,
    order.order_id,
    amountText(order.total),
    matchStatusText(order.match_status),
  ];
}
