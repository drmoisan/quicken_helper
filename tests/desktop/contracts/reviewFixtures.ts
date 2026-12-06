import type { MethodMap } from "../../../desktop/shared/protocol/v1-methods";
import type { ReviewRow } from "../../../desktop/shared/protocol/v1-review";

// Typed fixtures of the seven `review.*` methods for the protocol contract test. They are
// in their own module to keep the contract test file below the next file-size tier. Every
// value is synthetic (payee `Example Store`, key `txn-0001`, amount `-42.10`).

/** A `review.*` method name. */
export type ReviewMethod = Extract<keyof MethodMap, `review.${string}`>;

const widgetKey = "example-retailer:SYN-ORDER-0001:item:0";
const gadgetKey = "example-retailer:SYN-ORDER-0001:item:1";

const pendingRow: ReviewRow = {
  transaction_key: "txn-0001",
  date: "2025-03-04",
  payee: "Example Store",
  amount: "-42.10",
  review_state: "pending",
  flag_reasons: [],
  splits: [
    {
      position: 0,
      category: "Groceries",
      tag: "",
      memo: "Example Widget; Example Gadget",
      amount: "-42.10",
      item_keys: [widgetKey, gadgetKey],
    },
  ],
  items: [
    {
      item_key: widgetKey,
      description: "Example Widget",
      category: "Groceries",
      amount: "-30.00",
      flags: ["item_review"],
    },
    {
      item_key: gadgetKey,
      description: "Example Gadget",
      category: "Groceries",
      amount: "-12.10",
      flags: [],
    },
  ],
};

const flaggedRow: ReviewRow = {
  transaction_key: "txn-0002",
  date: null,
  payee: "Example Store",
  amount: "-7.00",
  review_state: "flagged",
  flag_reasons: ["missing_category"],
  splits: [],
  items: [
    {
      item_key: "example-retailer:SYN-ORDER-0002:item:0",
      description: "Example Widget",
      category: null,
      amount: null,
      flags: [],
    },
  ],
};

/** One typed params and result fixture per `review.*` method. */
export const reviewMethodFixtures: {
  readonly [M in ReviewMethod]: {
    readonly params: MethodMap[M]["params"];
    readonly result: MethodMap[M]["result"];
  };
} = {
  "review.items.set_category": {
    params: {
      transaction_key: "txn-0001",
      item_key: widgetKey,
      category: "Groceries",
    },
    result: { row: pendingRow },
  },
  "review.rows.approve": {
    params: { transaction_key: "txn-0001" },
    result: { row: { ...pendingRow, review_state: "approved" } },
  },
  "review.rows.approve_unflagged": {
    params: {},
    result: { approved_count: 1 },
  },
  "review.rows.list": {
    params: {},
    result: { split_mode: "per_category_tag", rows: [flaggedRow, pendingRow] },
  },
  "review.settings.set_split_mode": {
    params: { split_mode: "per_item" },
    result: { split_mode: "per_item" },
  },
  "review.splits.build": {
    params: { transaction_keys: ["txn-0001"] },
    result: { task_id: "task-9" },
  },
  "review.splits.set_tag": {
    params: { transaction_key: "txn-0001", position: 0, tag: "Gift" },
    result: {
      row: {
        ...pendingRow,
        splits: pendingRow.splits.map((split) => ({ ...split, tag: "Gift" })),
      },
    },
  },
};
