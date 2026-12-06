/**
 * The receipt panel reducer over `idle`, `running`, `imported`, `not_imported`, and `failed`
 * (spec `### Renderer panels`), and the narrowing of the `orders.receipts.import` task
 * result. The reducer is pure.
 */
import { isJsonObject } from "../../../shared/protocol/json-rpc";
import type { TaskError } from "../../../shared/protocol/v1-methods";

/** One numbered receipt line with its kind. */
export interface ReceiptLine {
  readonly number: number;
  readonly text: string;
  readonly kind: string;
}

/** The not-imported report of a receipt: its reason, flags, and stated amounts. */
export interface ReceiptNotImported {
  readonly reason: string;
  readonly flags: readonly string[];
  /** The stated amounts that are present, as `[name, amount]` pairs in report order. */
  readonly stated: readonly (readonly [string, string])[];
}

/** The narrowed `finished_result` of `orders.receipts.import`. */
export interface ReceiptImportResult {
  readonly status: "imported" | "not_imported";
  readonly orderIdentifier: string | null;
  readonly flags: readonly string[];
  readonly lines: readonly ReceiptLine[];
  readonly notImported: ReceiptNotImported | null;
}

/** The panel state. */
export type ReceiptImportState =
  | { readonly state: "idle" }
  | { readonly state: "running" }
  | { readonly state: "imported"; readonly result: ReceiptImportResult }
  | {
      readonly state: "not_imported";
      readonly result: ReceiptImportResult;
      readonly report: ReceiptNotImported;
    }
  | { readonly state: "failed"; readonly reason: string };

/** An event of the receipt panel. */
export type ReceiptImportEvent =
  | { readonly type: "started" }
  | {
      readonly type: "succeeded";
      readonly result: Readonly<Record<string, unknown>>;
    }
  | { readonly type: "failed"; readonly error: TaskError }
  | { readonly type: "rejected"; readonly reason: string };

/** The state before any import. */
export const initialReceiptState: ReceiptImportState = { state: "idle" };

/** The reason of a result that does not have the documented shape. */
export const MALFORMED_RESULT = "malformed_result";

/**
 * Return whether `value` is an array of strings.
 *
 * @param value The value to test.
 * @returns Whether every element is a string.
 */
function isStringArray(value: unknown): value is readonly string[] {
  return (
    Array.isArray(value) &&
    value.every((item: unknown) => typeof item === "string")
  );
}

/**
 * Return whether `value` is a numbered receipt line.
 *
 * @param value The value to test.
 * @returns Whether it has a numeric `number` and string `text` and `kind`.
 */
function isReceiptLine(value: unknown): value is ReceiptLine {
  return (
    isJsonObject(value) &&
    typeof value.number === "number" &&
    typeof value.text === "string" &&
    typeof value.kind === "string"
  );
}

/**
 * Narrow the `not_imported` entry of a result.
 *
 * @param value The entry, or null when the receipt was stored.
 * @returns The narrowed entry, null when absent, or undefined when malformed.
 */
function readNotImported(
  value: unknown,
): ReceiptNotImported | null | undefined {
  if (value === null) {
    return null;
  }
  if (
    !isJsonObject(value) ||
    typeof value.reason !== "string" ||
    !isStringArray(value.flags) ||
    !isJsonObject(value.stated)
  ) {
    return undefined;
  }
  const stated = Object.entries(value.stated).filter(
    (pair): pair is [string, string] => typeof pair[1] === "string",
  );
  return { reason: value.reason, flags: value.flags, stated };
}

/**
 * Narrow the task result of `orders.receipts.import`.
 *
 * @param result The `finished_result` of the task.
 * @returns The narrowed result, or null when it does not have the documented shape.
 */
export function readReceiptResult(
  result: Readonly<Record<string, unknown>>,
): ReceiptImportResult | null {
  const { status, lines, flags } = result;
  const identifier = result.order_identifier;
  const notImported = readNotImported(result.not_imported);
  if (
    (status !== "imported" && status !== "not_imported") ||
    !Array.isArray(lines) ||
    !lines.every(isReceiptLine) ||
    !isStringArray(flags) ||
    (identifier !== null && typeof identifier !== "string") ||
    notImported === undefined
  ) {
    return null;
  }
  return {
    status,
    orderIdentifier: identifier,
    flags,
    lines,
    notImported,
  };
}

/**
 * Return the reason of a failed import: `data.reason` when it is a string (for example
 * `too_large`, `encrypted_pdf`, `no_text_layer`, or `invalid_pdf`), otherwise the error code.
 *
 * @param error The error of the call or the task.
 * @returns The reason text.
 */
export function failureReason(error: TaskError): string {
  if (isJsonObject(error.data) && typeof error.data.reason === "string") {
    return error.data.reason;
  }
  return `error ${String(error.code)}`;
}

/**
 * Return the next panel state.
 *
 * @param state The current state.
 * @param event The event.
 * @returns The next state; `started` is ignored while an import runs.
 */
export function reduceReceiptImport(
  state: ReceiptImportState,
  event: ReceiptImportEvent,
): ReceiptImportState {
  switch (event.type) {
    case "started":
      return state.state === "running" ? state : { state: "running" };
    case "succeeded": {
      const result = readReceiptResult(event.result);
      if (result === null) {
        return { state: "failed", reason: MALFORMED_RESULT };
      }
      if (result.status === "imported") {
        return { state: "imported", result };
      }
      // A not-imported receipt must carry its report.
      return result.notImported === null
        ? { state: "failed", reason: MALFORMED_RESULT }
        : { state: "not_imported", result, report: result.notImported };
    }
    case "failed":
      return { state: "failed", reason: failureReason(event.error) };
    case "rejected":
      return { state: "failed", reason: event.reason };
  }
}
