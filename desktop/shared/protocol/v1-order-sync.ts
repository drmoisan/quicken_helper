/**
 * Hand-written TypeScript types of the sidecar protocol v1 methods `orders.sync.*` and
 * `orders.receipts.import` (issue 69). `v1-methods.ts` re-exports the public types, so
 * callers import them from there; the contract tests under tests/desktop/contracts pin them
 * to contracts/sidecar-protocol/v1.
 */

/** A retailer whose order history the session sync reads. */
export type SyncRetailer = "target" | "walmart";

/** An order or receipt reported and not stored, with its stated amounts (D14). */
export interface NotImportedEntry {
  readonly order_identifier: string;
  readonly reason: string;
  readonly flags: readonly string[];
  readonly stated: {
    readonly subtotal: string | null;
    readonly tax: string | null;
    readonly shipping: string | null;
    readonly fees: string | null;
    readonly discounts: string | null;
    readonly total: string | null;
  };
}

/** The counts and not-imported entries of one sync submission. */
export interface SyncCounts {
  readonly orders_parsed: number;
  readonly orders_created: number;
  readonly orders_updated: number;
  readonly orders_unchanged: number;
  readonly orders_before_start_date: number;
  readonly orders_not_imported: number;
  readonly not_imported: readonly NotImportedEntry[];
}

/** One retailer entry of the `orders.sync.status` result. */
export interface SyncStatusEntry {
  readonly retailer: SyncRetailer;
  readonly last_success_at: string | null;
  readonly last_result: SyncCounts | null;
  readonly last_error: {
    readonly code: number;
    readonly reason: string;
    readonly rule: string | null;
  } | null;
  readonly sync_start_date: string;
  readonly store_password: boolean;
  readonly login_stored: boolean;
}

/** Parameters of `orders.sync.submit`: the captured payloads of one retailer. */
export interface SyncSubmitParams {
  readonly retailer: SyncRetailer;
  readonly captured_at: string;
  readonly captures: readonly {
    readonly kind: "json" | "html";
    readonly rule: string;
    readonly body: string;
  }[];
}

/** Parameters of `orders.receipts.import`: pasted text or a base64 PDF. */
export interface ReceiptImportParams {
  readonly source:
    | { readonly kind: "text"; readonly text: string }
    | { readonly kind: "pdf_base64"; readonly data: string };
  readonly merchant?: string;
  readonly purchase_date?: string;
}

/**
 * Parameters of a method that names one sync retailer. `v1-methods.ts` uses it in
 * MethodMap and does not re-export it.
 */
export interface RetailerParams {
  readonly retailer: SyncRetailer;
}
