import { isJsonObject } from "../../shared/protocol/json-rpc";
import type {
  ReviewRow,
  ReviewRowsListResult,
  SplitMode,
} from "../../shared/protocol/v1-review";
import type { DescribedError } from "../merge/errorMessages";
import type { RunnerAction } from "../merge/useSidecarTask";
import { describeReviewError } from "./reviewFormat";

/** State of the review view. */
export interface ReviewViewState {
  /** The rows of the last list call in sidecar order (SB24), keyed by `transaction_key`. */
  readonly rows: readonly ReviewRow[];
  /** The split mode of the last list call, or null before the first list. */
  readonly splitMode: SplitMode | null;
  /** The transaction keys of the expanded rows. */
  readonly expanded: ReadonlySet<string>;
  /** Whether a user action is in progress; every control is disabled meanwhile. */
  readonly running: boolean;
  /** The status lines of the review status region. */
  readonly statusLines: readonly string[];
  /** The current alert, or null. */
  readonly alert: DescribedError | null;
}

/** Actions of the review view: the shared runner actions and the view's own actions. */
export type ReviewAction =
  | RunnerAction
  | { readonly type: "listLoaded"; readonly result: unknown }
  | { readonly type: "rowUpdated"; readonly row: ReviewRow }
  | { readonly type: "rowToggled"; readonly transactionKey: string }
  | { readonly type: "splitModeSet"; readonly splitMode: SplitMode }
  | { readonly type: "statusReported"; readonly line: string };

/** The state before the first list call. */
export const initialReviewViewState: ReviewViewState = {
  rows: [],
  splitMode: null,
  expanded: new Set<string>(),
  running: false,
  statusLines: [],
  alert: null,
};

/** The alert shown when a list result has no row array. */
export const UNREADABLE_LIST_ALERT: DescribedError = {
  severity: "error",
  text: "The review list could not be read.",
};

/**
 * Return whether a list result has the `review.rows.list` shape: an object with a row
 * array and a string split mode. The sidecar result is not re-validated by `callMethod`,
 * so a malformed result is detected here instead of failing on render; the row contents
 * are pinned to the schema by the contract tests.
 *
 * @param result The list result as received.
 * @returns True when the result has a row array and a split mode.
 */
export function isRowsListResult(
  result: unknown,
): result is ReviewRowsListResult {
  return (
    isJsonObject(result) &&
    Array.isArray(result.rows) &&
    typeof result.split_mode === "string"
  );
}

/**
 * Apply a list result: a readable result replaces the rows and the split mode, and an
 * unreadable one empties the list and sets the alert.
 *
 * @param state The current state.
 * @param result The list result as received.
 * @returns The next state.
 */
function applyList(state: ReviewViewState, result: unknown): ReviewViewState {
  if (!isRowsListResult(result)) {
    return { ...state, rows: [], alert: UNREADABLE_LIST_ALERT };
  }
  return { ...state, rows: result.rows, splitMode: result.split_mode };
}

/**
 * Replace the row whose `transaction_key` equals that of `row`; other rows are unchanged.
 *
 * @param rows The current rows.
 * @param row The updated row.
 * @returns The rows with the replacement.
 */
function replaceRow(
  rows: readonly ReviewRow[],
  row: ReviewRow,
): readonly ReviewRow[] {
  return rows.map((current) =>
    current.transaction_key === row.transaction_key ? row : current,
  );
}

/**
 * Return the expanded keys with `transactionKey` added, or removed when present.
 *
 * @param expanded The current expanded keys.
 * @param transactionKey The toggled key.
 * @returns The new set of expanded keys.
 */
function toggleKey(
  expanded: ReadonlySet<string>,
  transactionKey: string,
): ReadonlySet<string> {
  const next = new Set(expanded);
  // Toggle: remove a present key, add an absent one.
  if (next.has(transactionKey)) {
    next.delete(transactionKey);
  } else {
    next.add(transactionKey);
  }
  return next;
}

/**
 * Apply a failed action: a -32006 cancellation replaces the status lines without an
 * alert, -32005 while cancelling changes nothing, and every other error sets the alert.
 *
 * @param state The current state.
 * @param action The failed action.
 * @returns The next state.
 */
function applyFailure(
  state: ReviewViewState,
  action: Extract<ReviewAction, { readonly type: "failed" }>,
): ReviewViewState {
  const described = describeReviewError(
    action.error,
    action.cancelling === true,
  );
  if (described === null) {
    return state;
  }
  if (described.severity === "info") {
    return { ...state, statusLines: [described.text], alert: null };
  }
  return { ...state, alert: described };
}

/**
 * The review view reducer.
 *
 * @param state The current state.
 * @param action The action.
 * @returns The next state.
 */
export function reviewReducer(
  state: ReviewViewState,
  action: ReviewAction,
): ReviewViewState {
  // One case per action type; the compiler checks that the switch is exhaustive.
  switch (action.type) {
    case "taskStarted":
      return { ...state, running: true, alert: null };
    case "taskEnded":
      return { ...state, running: false };
    case "failed":
      return applyFailure(state, action);
    case "listLoaded":
      return applyList(state, action.result);
    case "rowUpdated":
      return { ...state, rows: replaceRow(state.rows, action.row) };
    case "rowToggled":
      return {
        ...state,
        expanded: toggleKey(state.expanded, action.transactionKey),
      };
    case "splitModeSet":
      return { ...state, splitMode: action.splitMode };
    case "statusReported":
      return { ...state, statusLines: [action.line] };
  }
}
