/**
 * Synthetic payloads and render helpers shared by the OrdersView test files.
 */
import { screen } from "@testing-library/react";
import { createElement } from "react";

import type {
  OrdersCandidateTransaction,
  OrdersMatchListResult,
  OrdersOrderDetail,
  OrdersOrderSummary,
  OrdersReviewRow,
} from "../../../../desktop/shared/protocol/v1-methods";
import { OrdersView } from "../../../../desktop/renderer/orders/OrdersView";
import type { OrderSourceEntry } from "../../../../desktop/renderer/orders/sources";
import {
  renderWithApi,
  settle,
  type FakeMergeApi,
} from "../merge/fakeMergeApi";

export const KEY_A = "ab".repeat(32);
export const KEY_B = "cd".repeat(32);
export const KEY_C = "ef".repeat(32);

/** Build an order summary for order `orderId` with match status `status`. */
export function summary(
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

export const target = {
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

export const detail: OrdersOrderDetail = {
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
export function review(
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
export function candidate(
  key: string,
  payee: string,
  amount: string,
): OrdersCandidateTransaction {
  return {
    transaction_key: key,
    account: "Checking",
    date: null,
    amount,
    payee,
  };
}

export const emptyMatchList: OrdersMatchListResult = {
  matches: [],
  reviews: [],
  candidates: [],
};

export const reviewList: OrdersMatchListResult = {
  matches: [match],
  reviews: [review("charge", "20.00")],
  candidates: [
    candidate(KEY_B, "Synthetic Store", "-20.00"),
    candidate(KEY_C, "Other Store", "-30.00"),
  ],
};

/** Queue one `orders.list` and one `orders.match.list` answer. */
export function queueLists(
  api: FakeMergeApi,
  orders: readonly OrdersOrderSummary[] = [],
  matchList: OrdersMatchListResult = emptyMatchList,
): void {
  api.respond("orders.list", { orders });
  api.respond("orders.match.list", matchList);
}

/**
 * Render OrdersView over `api` with the injected `sources` and settle. The default is an
 * empty registry, so a test never mounts the shipped panels, whose bridge calls the
 * unscripted fake would reject.
 */
export async function renderOrders(
  api: FakeMergeApi,
  sources: readonly OrderSourceEntry[] = [],
): Promise<void> {
  renderWithApi(api, createElement(OrdersView, { sources }));
  await settle();
}

/** The accessible names of the Pair buttons. */
export function pairButtonNames(): string[] {
  return screen
    .queryAllByRole("button", { name: /^Pair / })
    .map((button) => button.textContent);
}
