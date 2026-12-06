import { screen, within } from "@testing-library/react";
import { createElement } from "react";

import type {
  ReviewItem,
  ReviewRow,
  ReviewSplit,
} from "../../../../desktop/shared/protocol/v1-review";
import { ReviewView } from "../../../../desktop/renderer/review/ReviewView";
import {
  renderWithApi,
  rowAt,
  settle,
  type FakeMergeApi,
} from "../merge/fakeMergeApi";

/** Build a split with synthetic defaults; `overrides` replaces any field. */
export function split(overrides: Partial<ReviewSplit> = {}): ReviewSplit {
  return {
    position: 0,
    category: "Household",
    tag: "",
    memo: "Example Widget",
    amount: "-42.10",
    item_keys: ["item-0001"],
    ...overrides,
  };
}

/** Build an item with synthetic defaults; `overrides` replaces any field. */
export function item(overrides: Partial<ReviewItem> = {}): ReviewItem {
  return {
    item_key: "item-0001",
    description: "Example Widget",
    category: "Household",
    amount: "42.10",
    flags: [],
    ...overrides,
  };
}

/** Build a row with synthetic defaults; `overrides` replaces any field. */
export function row(
  key: string,
  overrides: Partial<ReviewRow> = {},
): ReviewRow {
  return {
    transaction_key: key,
    date: "2025-03-04",
    payee: "Example Store",
    amount: "-42.10",
    review_state: "pending",
    flag_reasons: [],
    splits: [split()],
    items: [item()],
    ...overrides,
  };
}

/** A flagged row `txn-0002` that the sidecar lists before the pending row `txn-0001`. */
export const flaggedRow = row("txn-0002", {
  review_state: "flagged",
  flag_reasons: ["item_review"],
  items: [item({ flags: ["item_review"] })],
});

/** The pending row `txn-0001`. */
export const pendingRow = row("txn-0001");

/** Queue one `review.rows.list` result with `rows` in the given order. */
export function queueRows(
  api: FakeMergeApi,
  rows: readonly ReviewRow[] = [flaggedRow, pendingRow],
  splitMode = "per_category_tag",
): void {
  api.respond("review.rows.list", { split_mode: splitMode, rows });
}

/** Render ReviewView for `api` and let the initial list call settle. */
export async function renderReview(api: FakeMergeApi): Promise<void> {
  renderWithApi(api, createElement(ReviewView));
  await settle();
}

/** The list entry of the row with transaction key `key`. */
export function rowEntry(key: string): HTMLElement {
  return screen.getByRole("listitem", { name: `Transaction ${key}` });
}

/** The summary texts of the listed rows, in display order. */
export function rowSummaries(): string[] {
  const list = screen.getByRole("list", { name: "Review rows" });
  return Array.from(
    list.querySelectorAll<HTMLElement>(":scope > li"),
    (entry) => rowAt(Array.from(entry.querySelectorAll("p")), 0).textContent,
  );
}

/** The button named `name` inside the row with transaction key `key`. */
export function rowButton(key: string, name: string): HTMLElement {
  return within(rowEntry(key)).getByRole("button", { name });
}
