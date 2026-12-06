/**
 * Hand-written TypeScript types of the seven `review.*` methods of the sidecar protocol v1
 * (issue 68, SB27). The shapes mirror contracts/sidecar-protocol/v1/review.schema.json and the
 * review method schemas; `MethodMap` in v1-methods.ts extends `ReviewMethodMap`. This module
 * imports nothing, so it stays in the shared layer without dependencies.
 */

/** A flag reason code of a review row or item (SB12). */
export type FlagReason =
  | "order_unreconciled"
  | "charge_mismatch"
  | "multi_charge_unreconciled"
  | "tax_inconsistent"
  | "sub_cent_amount"
  | "missing_category"
  | "zero_amount"
  | "deposit_unlinked"
  | "charge_items_unknown"
  | "fee_kinds_unknown"
  | "category_field_too_long"
  | "item_low_confidence"
  | "item_review";

/** The split mode setting `splits.mode`. */
export type SplitMode = "per_category_tag" | "per_item";

/** The review state of a built transaction (SB21). */
export type ReviewState = "pending" | "flagged" | "approved";

/** One stored split of a review row; `amount` is a decimal string. */
export interface ReviewSplit {
  readonly position: number;
  readonly category: string;
  readonly tag: string;
  readonly memo: string;
  readonly amount: string;
  readonly item_keys: readonly string[];
}

/** One order item of a review row; `amount` is a decimal string or null. */
export interface ReviewItem {
  readonly item_key: string;
  readonly description: string;
  readonly category: string | null;
  readonly amount: string | null;
  readonly flags: readonly FlagReason[];
}

/** One built transaction with its splits and items; `date` is ISO or null. */
export interface ReviewRow {
  readonly transaction_key: string;
  readonly date: string | null;
  readonly payee: string;
  readonly amount: string;
  readonly review_state: ReviewState;
  readonly flag_reasons: readonly FlagReason[];
  readonly splits: readonly ReviewSplit[];
  readonly items: readonly ReviewItem[];
}

/** Result of a review method that returns one row. */
export interface ReviewRowResult {
  readonly row: ReviewRow;
}

/** Result of `review.rows.list`. */
export interface ReviewRowsListResult {
  readonly split_mode: SplitMode;
  readonly rows: readonly ReviewRow[];
}

/** The `task.finished` result of `review.splits.build`. */
export interface ReviewBuildFinishedResult {
  readonly built: number;
  readonly unchanged: number;
  readonly flagged: number;
}

/** Parameters of a review method that takes no arguments. */
type ReviewEmptyParams = Record<string, never>;

/** The seven review method names mapped to their parameter and result types. */
export interface ReviewMethodMap {
  "review.items.set_category": {
    params: {
      readonly transaction_key: string;
      readonly item_key: string;
      readonly category: string;
    };
    result: ReviewRowResult;
  };
  "review.rows.approve": {
    params: { readonly transaction_key: string };
    result: ReviewRowResult;
  };
  "review.rows.approve_unflagged": {
    params: ReviewEmptyParams;
    result: { readonly approved_count: number };
  };
  "review.rows.list": {
    params: ReviewEmptyParams;
    result: ReviewRowsListResult;
  };
  "review.settings.set_split_mode": {
    params: { readonly split_mode: SplitMode };
    result: { readonly split_mode: SplitMode };
  };
  "review.splits.build": {
    params: { readonly transaction_keys?: readonly string[] };
    result: { readonly task_id: string };
  };
  "review.splits.set_tag": {
    params: {
      readonly transaction_key: string;
      readonly position: number;
      readonly tag: string;
    };
    result: ReviewRowResult;
  };
}

// Records keyed by every member: the compiler rejects a missing or unknown key, so the
// derived lists always equal the unions.
const flagReasonRecord: Readonly<Record<FlagReason, true>> = {
  order_unreconciled: true,
  charge_mismatch: true,
  multi_charge_unreconciled: true,
  tax_inconsistent: true,
  sub_cent_amount: true,
  missing_category: true,
  zero_amount: true,
  deposit_unlinked: true,
  charge_items_unknown: true,
  fee_kinds_unknown: true,
  category_field_too_long: true,
  item_low_confidence: true,
  item_review: true,
};

const splitModeRecord: Readonly<Record<SplitMode, true>> = {
  per_category_tag: true,
  per_item: true,
};

/** Every flag reason code, in SB12 order. */
export const FLAG_REASONS: readonly FlagReason[] = Object.keys(
  flagReasonRecord,
).filter((name): name is FlagReason => Object.hasOwn(flagReasonRecord, name));

/** Every split mode, default first. */
export const SPLIT_MODES: readonly SplitMode[] = Object.keys(
  splitModeRecord,
).filter((name): name is SplitMode => Object.hasOwn(splitModeRecord, name));

/** A record keyed by every review method name, spread into the v1 method record. */
export const REVIEW_METHOD_NAME_RECORD: Readonly<
  Record<keyof ReviewMethodMap, true>
> = {
  "review.items.set_category": true,
  "review.rows.approve": true,
  "review.rows.approve_unflagged": true,
  "review.rows.list": true,
  "review.settings.set_split_mode": true,
  "review.splits.build": true,
  "review.splits.set_tag": true,
};
