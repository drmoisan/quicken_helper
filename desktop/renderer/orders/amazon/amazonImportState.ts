import type { TaskError } from "../../../shared/protocol/v1-methods";
import {
  describeTaskError,
  type DescribedError,
} from "../../merge/errorMessages";
import {
  errorLocationLines,
  summaryLines,
  type AmazonImportSummary,
} from "./amazonImportApi";

/**
 * The note shown after a cancelled or failed import (PD-11, OD-24): each order is saved
 * in its own transaction, so orders saved before the stop remain, and a re-import of the
 * same export completes the import without duplicates.
 */
export const PARTIAL_IMPORT_NOTE =
  "Orders already saved remain saved. Importing the same export again completes the import.";

/** The text shown when a finished import result cannot be read. */
export const UNREADABLE_RESULT_TEXT =
  "The import finished, but its result could not be read.";

/** The state of the Amazon import panel. */
export interface AmazonImportState {
  /** The status lines: the result summary, or the error location and the note. */
  readonly statusLines: readonly string[];
  /** The current alert, or null. */
  readonly alert: DescribedError | null;
}

/** The actions of the Amazon import panel. */
export type AmazonImportAction =
  | { readonly type: "started" }
  | { readonly type: "succeeded"; readonly summary: AmazonImportSummary }
  | { readonly type: "unreadableResult" }
  | { readonly type: "failed"; readonly error: TaskError }
  | { readonly type: "cancelFailed"; readonly error: TaskError };

/** The panel state before any import. */
export const initialAmazonImportState: AmazonImportState = {
  statusLines: [],
  alert: null,
};

/**
 * Return the next panel state.
 *
 * - `started` clears the lines and the alert.
 * - `succeeded` shows the result summary.
 * - `unreadableResult` shows an error alert.
 * - `failed` (a failed or cancelled task) shows the error alert, the error location
 *   lines, and the partial-import note.
 * - `cancelFailed` shows the error of a failed cancel request and keeps the lines; a
 *   -32005 cancel error is ignored.
 *
 * @param state The current state.
 * @param action The action.
 * @returns The next state.
 */
export function amazonImportReducer(
  state: AmazonImportState,
  action: AmazonImportAction,
): AmazonImportState {
  switch (action.type) {
    case "started":
      return initialAmazonImportState;
    case "succeeded":
      return { statusLines: summaryLines(action.summary), alert: null };
    case "unreadableResult":
      return {
        statusLines: [],
        alert: { severity: "error", text: UNREADABLE_RESULT_TEXT },
      };
    case "failed":
      return {
        statusLines: [...errorLocationLines(action.error), PARTIAL_IMPORT_NOTE],
        alert: describeTaskError(action.error),
      };
    case "cancelFailed":
      return {
        ...state,
        alert: describeTaskError(action.error, { cancelling: true }),
      };
  }
}
