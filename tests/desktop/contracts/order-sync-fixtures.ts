import type {
  MethodMap,
  MethodName,
  NotImportedEntry,
  SyncCounts,
} from "../../../desktop/shared/protocol/v1-methods";

/** The order sync and receipt methods of this feature (issue 69). */
export type OrderSyncMethod = Extract<
  MethodName,
  `orders.sync.${string}` | "orders.receipts.import"
>;

// A synthetic not-imported entry: the stated subtotal does not equal the item totals.
const notImported: NotImportedEntry = {
  order_identifier: "SYN-ORDER-0002",
  reason: "items_subtotal",
  flags: [],
  stated: {
    subtotal: "9.00",
    tax: "0.50",
    shipping: "0.00",
    fees: null,
    discounts: null,
    total: "9.50",
  },
};

const counts: SyncCounts = {
  orders_parsed: 2,
  orders_created: 1,
  orders_updated: 0,
  orders_unchanged: 0,
  orders_before_start_date: 0,
  orders_not_imported: 1,
  not_imported: [notImported],
};

/** One typed fixture per order sync or receipt method, all synthetic. */
export const orderSyncFixtures: {
  readonly [M in OrderSyncMethod]: {
    readonly params: MethodMap[M]["params"];
    readonly result: MethodMap[M]["result"];
  };
} = {
  "orders.receipts.import": {
    params: {
      source: { kind: "text", text: "EXAMPLE MARKET\n2026-01-15\nTOTAL 4.00" },
      merchant: "EXAMPLE MARKET",
      purchase_date: "2026-01-15",
    },
    result: { task_id: "task-8" },
  },
  "orders.sync.clear_login": {
    params: { retailer: "walmart" },
    result: { cleared: true },
  },
  "orders.sync.login_secret": {
    params: { retailer: "target" },
    result: { enabled: false },
  },
  "orders.sync.set_login": {
    params: {
      retailer: "target",
      username: "synthetic-user",
      password: "synthetic-password",
    },
    result: { stored: true },
  },
  "orders.sync.status": {
    params: {},
    result: {
      retailers: [
        {
          retailer: "target",
          last_success_at: "2026-01-20T09:30:00+00:00",
          last_result: counts,
          last_error: null,
          sync_start_date: "2025-01-01",
          store_password: true,
          login_stored: true,
        },
        {
          retailer: "walmart",
          last_success_at: null,
          last_result: null,
          last_error: {
            code: -32004,
            reason: "unknown_shape",
            rule: "order_list",
          },
          sync_start_date: "2025-01-01",
          store_password: false,
          login_stored: false,
        },
      ],
    },
  },
  "orders.sync.submit": {
    params: {
      retailer: "target",
      captured_at: "2026-01-20T09:30:00+00:00",
      captures: [
        { kind: "json", rule: "order_history", body: '{"orders":[]}' },
      ],
    },
    result: { task_id: "task-9" },
  },
};
