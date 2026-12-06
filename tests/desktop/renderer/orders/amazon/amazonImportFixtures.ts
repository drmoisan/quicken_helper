/**
 * Synthetic `orders.amazon.import` payloads shared by the Amazon panel test files.
 */
import type { TaskError } from "../../../../../desktop/shared/protocol/v1-methods";

/** A finished result with distinct values in every count field. */
export const importResult: Readonly<Record<string, unknown>> = {
  orders_imported: 3,
  items_imported: 5,
  charges_imported: 4,
  skipped_before_start_count: 2,
  cancelled_row_count: 1,
  orphan_refund_count: 6,
  skipped_non_usd_count: 7,
  flagged_order_count: 8,
  flags: { unshipped_items: 1, amount_reconciliation: 2 },
  ignored_files: ["Digital.Orders.1.csv", "Notes.txt.csv"],
  unrecognized_columns: ["Synthetic Extra"],
};

/** The display lines of `importResult`, in panel order. */
export const importResultLines: readonly string[] = [
  "Orders imported: 3",
  "Items imported: 5",
  "Charges imported: 4",
  "Orders before the sync start date: 2",
  "Cancelled rows excluded: 1",
  "Return or refund rows without an order: 6",
  "Non-USD orders skipped: 7",
  "Orders flagged for review: 8",
  "Flag amount_reconciliation: 2",
  "Flag unshipped_items: 1",
  "Ignored files: Digital.Orders.1.csv, Notes.txt.csv",
  "Unrecognized columns: Synthetic Extra",
];

/** A -32004 value error that locates one cell. */
export const valueError: TaskError = {
  code: -32004,
  message: "input_parse_error",
  data: {
    detail:
      "Retail.OrderHistory.1.csv: column Unit Price, row 4: not an amount",
    file: "Retail.OrderHistory.1.csv",
    column: "Unit Price",
    row: 4,
  },
};

/** A -32004 header error that lists the column differences. */
export const headerError: TaskError = {
  code: -32004,
  message: "input_parse_error",
  data: {
    detail: "Retail.OrderHistory.1.csv: header differences",
    file: "Retail.OrderHistory.1.csv",
    missing_columns: ["Order ID", "Unit Price"],
    unexpected_columns: ["Synthetic Total"],
  },
};

/** A -32004 order error that names the first row and the failed check. */
export const orderError: TaskError = {
  code: -32004,
  message: "input_parse_error",
  data: {
    detail: "Retail.OrderHistory.1.csv: row 2: check positivity failed",
    file: "Retail.OrderHistory.1.csv",
    row: 2,
    check: "positivity",
  },
};

/** The -32006 error of a cancelled task. */
export const cancelledError: TaskError = {
  code: -32006,
  message: "task_cancelled",
};
