import { isJsonObject } from "../../shared/protocol/json-rpc";
import { ErrorCode, type TaskError } from "../../shared/protocol/v1-methods";
import type {
  FlagReason,
  ReviewSplit,
  ReviewState,
  SplitMode,
} from "../../shared/protocol/v1-review";
import {
  describeTaskError,
  errorMessageText,
  type DescribedError,
} from "../merge/errorMessages";
import type { TaskResult } from "../merge/rowFormat";

/** The display label of each review state (SB21). */
export const REVIEW_STATE_LABELS: Readonly<Record<ReviewState, string>> = {
  pending: "Pending",
  flagged: "Flagged",
  approved: "Approved",
};

/** The display label of each flag reason code (SB12). */
export const FLAG_REASON_LABELS: Readonly<Record<FlagReason, string>> = {
  order_unreconciled: "Order does not reconcile",
  charge_mismatch: "Charge does not match the order",
  multi_charge_unreconciled: "Charges do not reconcile",
  tax_inconsistent: "Tax is inconsistent",
  sub_cent_amount: "Amount below one cent",
  missing_category: "Item without a category",
  zero_amount: "Every split is zero",
  deposit_unlinked: "Deposit not linked to an item",
  charge_items_unknown: "Charge items unknown",
  fee_kinds_unknown: "Fee kinds unknown",
  category_field_too_long: "Category and tag too long",
  item_low_confidence: "Low-confidence category",
  item_review: "Category needs review",
};

/** The display label of each split mode. */
export const SPLIT_MODE_LABELS: Readonly<Record<SplitMode, string>> = {
  per_category_tag: "One split per category and tag",
  per_item: "One split per item",
};

// Lookup maps over the label records: a Map read takes no computed member access, and
// the records stay the exhaustive source that the compiler checks.
const reviewStateLabels = new Map(Object.entries(REVIEW_STATE_LABELS));
const flagReasonLabels = new Map(Object.entries(FLAG_REASON_LABELS));
const splitModeLabels = new Map(Object.entries(SPLIT_MODE_LABELS));

/**
 * Return the label of a review state, or the state itself when it has no label.
 *
 * @param state The review state as received.
 * @returns The label.
 */
export function reviewStateLabel(state: string): string {
  return reviewStateLabels.get(state) ?? state;
}

/**
 * Return the label of a flag reason, or the code itself for a code this view does not
 * know (the sidecar result is not re-validated, and a later protocol may add codes).
 *
 * @param reason The flag reason code as received.
 * @returns The label.
 */
export function flagReasonLabel(reason: string): string {
  return flagReasonLabels.get(reason) ?? reason;
}

/**
 * Return the label of a split mode, or the mode itself when it has no label.
 *
 * @param mode The split mode.
 * @returns The label.
 */
export function splitModeLabel(mode: string): string {
  return splitModeLabels.get(mode) ?? mode;
}

/** The text shown for an item amount the retailer did not state. */
export const OMITTED_AMOUNT_TEXT = "Not stated";

/** The text shown for a build error that requires a loaded QIF file. */
export const QIF_REQUIRED_TEXT =
  "Load a QIF file before building splits; the build reads the payee and date from it.";

/**
 * Return the display text of an amount: the received decimal string unchanged, or the
 * omitted-amount text for null. No arithmetic is applied to money (SB28).
 *
 * @param amount The decimal amount text, or null.
 * @returns The display text.
 */
export function amountText(amount: string | null): string {
  return amount ?? OMITTED_AMOUNT_TEXT;
}

/**
 * Return the display text of an ISO date, or an empty string for an undated row.
 *
 * @param date The ISO date text, or null.
 * @returns The display text.
 */
export function dateText(date: string | null): string {
  return date ?? "";
}

/**
 * Return the labels of the flag reasons, joined by commas, or an empty string.
 *
 * @param reasons The flag reason codes.
 * @returns The joined labels.
 */
export function flagReasonsText(reasons: readonly FlagReason[]): string {
  return reasons.map((reason) => flagReasonLabel(reason)).join(", ");
}

/**
 * Return the category field of a split: the category, followed by `/` and the tag when the
 * split carries a tag.
 *
 * @param split The split.
 * @returns The category text.
 */
export function splitCategoryText(split: ReviewSplit): string {
  return split.tag === "" ? split.category : `${split.category}/${split.tag}`;
}

/**
 * Return the text of one count of a build result, or `0` when the value is not a number.
 *
 * @param value The count value as received.
 * @returns The count text.
 */
function countText(value: unknown): string {
  return typeof value === "number" ? String(value) : "0";
}

/**
 * Return the status line of a finished build task.
 *
 * @param result The `task.finished` result of `review.splits.build`.
 * @returns The status line.
 */
export function buildSummaryLine(result: TaskResult): string {
  return `Built ${countText(result.built)}, unchanged ${countText(result.unchanged)}, flagged ${countText(result.flagged)}.`;
}

/**
 * Return the status line of an approve-all-unflagged call.
 *
 * @param approvedCount The number of approved rows.
 * @returns The status line.
 */
export function approvedSummaryLine(approvedCount: number): string {
  return `Approved ${String(approvedCount)} unflagged rows.`;
}

/**
 * Return the `data.required` value of an error, or null when it carries none.
 *
 * @param error The error object.
 * @returns The required precondition name, or null.
 */
function requiredOf(error: TaskError): string | null {
  const required: unknown = isJsonObject(error.data)
    ? error.data.required
    : undefined;
  return typeof required === "string" ? required : null;
}

/**
 * Describe a sidecar error of the review view. A -32002 error with `data.required`
 * `qif_loaded` asks for a loaded QIF file; any other -32002 error shows its message and
 * detail; every other code is described as in the Merge views.
 *
 * @param error The error object.
 * @param cancelling True when the request was `task.cancel`.
 * @returns The severity and text, or null when the error is ignored.
 */
export function describeReviewError(
  error: TaskError,
  cancelling: boolean,
): DescribedError | null {
  if (error.code !== ErrorCode.invalidState) {
    return describeTaskError(error, { cancelling });
  }
  // The Merge text for -32002 names the Merge session, so the review view writes its own.
  return requiredOf(error) === "qif_loaded"
    ? { severity: "error", text: QIF_REQUIRED_TEXT }
    : { severity: "error", text: errorMessageText(error) };
}
