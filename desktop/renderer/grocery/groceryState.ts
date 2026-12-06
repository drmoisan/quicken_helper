import type {
  GroceryAnalysisFinishedResult,
  GroceryCorrectResult,
  GroceryOverridesResult,
  GroceryReportResult,
} from "../../shared/protocol/v1-grocery";
import type {
  GroceryError,
  GroceryServiceStatus,
  GroceryTaskFinished,
} from "./groceryApi";
import { readAnalysisFinished } from "./groceryResults";

/** User-facing text for a busy sidecar. */
export const BUSY_TEXT =
  "Another operation is running. Try again when it finishes.";
/** User-facing text for a request that failed without a message. */
export const REQUEST_FAILED_TEXT = "The grocery request failed.";
/** User-facing text for an analysis that failed without a message. */
export const ANALYSIS_FAILED_TEXT = "The grocery analysis failed.";
/** User-facing text for an analysis result the view cannot read. */
export const MALFORMED_ANALYSIS_TEXT =
  "The grocery analysis returned a result that cannot be read.";
/** User-facing text for the `fatal` status. */
export const FATAL_TEXT =
  "The grocery service is not available. Restart the application.";
/** User-facing text for a correction that changed the lists. */
export const CORRECTION_APPLIED_TEXT =
  "The correction was saved. The next analysis uses the corrected list.";
/** User-facing text for a correction that changed nothing. */
export const CORRECTION_UNCHANGED_TEXT =
  "The lists already hold this classification.";

const CODE_BUSY = -32007;

/**
 * The states of the analysis the view starts on open. `opening` lasts from the first
 * ready status until both start-up reads are answered; `waiting` lasts from a busy
 * answer to the analysis start until another task ends.
 */
export type AnalysisPhase =
  | "idle"
  | "opening"
  | "starting"
  | "waiting"
  | "running"
  | "completed"
  | "disabled"
  | "failed";

/** The whole state of the grocery report view. */
export interface GroceryState {
  readonly status: GroceryServiceStatus;
  readonly phase: AnalysisPhase;
  readonly taskId: string | null;
  /** Task ends that arrived before the `grocery.analysis.run` response named the task. */
  readonly buffered: readonly GroceryTaskFinished[];
  readonly summary: GroceryAnalysisFinishedResult | null;
  /**
   * Incremented when both start-up reads are answered, and again when a task ends after
   * a busy answer to the analysis start; the view sends one start request per value.
   */
  readonly analysisRequests: number;
  /** True when the first report request of the view was answered (result, error, or -32007). */
  readonly reportAnswered: boolean;
  /** True when the first override status request of the view was answered. */
  readonly overridesAnswered: boolean;
  /** Incremented per report request to send; the view sends one request per value. */
  readonly reportRequests: number;
  /** True when a report request was answered -32007 and waits for the running task. */
  readonly reportWaiting: boolean;
  readonly report: GroceryReportResult | null;
  /** Incremented per override status request to send. */
  readonly overridesRequests: number;
  /** True when an override status request was answered -32007 and waits for the running task. */
  readonly overridesWaiting: boolean;
  readonly overrides: GroceryOverridesResult | null;
  /** The description whose correction is in flight, or null. */
  readonly correcting: string | null;
  readonly notice: string | null;
  readonly errorText: string | null;
}

/** The actions of the reducer. */
export type GroceryAction =
  | { readonly type: "status_changed"; readonly status: GroceryServiceStatus }
  | { readonly type: "analysis_started"; readonly taskId: string }
  | { readonly type: "analysis_rejected"; readonly error: GroceryError }
  | { readonly type: "task_finished"; readonly finished: GroceryTaskFinished }
  | { readonly type: "report_loaded"; readonly report: GroceryReportResult }
  | { readonly type: "report_failed"; readonly error: GroceryError }
  | {
      readonly type: "overrides_loaded";
      readonly overrides: GroceryOverridesResult;
    }
  | { readonly type: "overrides_failed"; readonly error: GroceryError }
  | { readonly type: "correction_submitted"; readonly description: string }
  | { readonly type: "correction_done"; readonly outcome: GroceryCorrectResult }
  | { readonly type: "correction_failed"; readonly error: GroceryError };

/** The state before the first status is known. */
export const INITIAL_STATE: GroceryState = {
  status: "starting",
  phase: "idle",
  taskId: null,
  buffered: [],
  summary: null,
  analysisRequests: 0,
  reportAnswered: false,
  overridesAnswered: false,
  reportRequests: 0,
  reportWaiting: false,
  report: null,
  overridesRequests: 0,
  overridesWaiting: false,
  overrides: null,
  correcting: null,
  notice: null,
  errorText: null,
};

/**
 * Describe a request error for the user.
 *
 * @param error The error of the response.
 * @returns The busy text for -32007; otherwise the message, or a generic text when empty.
 */
export function describeError(error: GroceryError): string {
  if (error.code === CODE_BUSY) {
    return BUSY_TEXT;
  }
  return error.message === "" ? REQUEST_FAILED_TEXT : error.message;
}

/**
 * Release the requests that waited for a running task, after any task has ended.
 *
 * @param state The state after the task end was applied.
 * @param refreshReport Whether the report is requested again although none waited.
 * @returns The state with each waiting request counted as a request to send.
 */
function releaseWaiting(
  state: GroceryState,
  refreshReport: boolean,
): GroceryState {
  return {
    ...state,
    reportWaiting: false,
    reportRequests:
      state.reportRequests + (state.reportWaiting || refreshReport ? 1 : 0),
    overridesWaiting: false,
    overridesRequests:
      state.overridesRequests + (state.overridesWaiting ? 1 : 0),
  };
}

/** Apply the end of a task: the analysis of this view, or a task of another view. */
function applyTaskFinished(
  state: GroceryState,
  finished: GroceryTaskFinished,
): GroceryState {
  if (state.phase === "starting") {
    return { ...state, buffered: [...state.buffered, finished] };
  }
  if (state.phase === "waiting") {
    // The task that made the sidecar busy ended, so the analysis start is sent again.
    return releaseWaiting(
      {
        ...state,
        phase: "starting",
        analysisRequests: state.analysisRequests + 1,
      },
      false,
    );
  }
  if (state.phase !== "running" || finished.taskId !== state.taskId) {
    // Another task ended: the sidecar is free again, so waiting requests are sent.
    return releaseWaiting(state, false);
  }
  if (finished.outcome !== "succeeded") {
    const message = finished.error?.message ?? "";
    return releaseWaiting(
      {
        ...state,
        phase: "failed",
        taskId: null,
        errorText: message === "" ? ANALYSIS_FAILED_TEXT : message,
      },
      false,
    );
  }
  const summary = readAnalysisFinished(finished.result);
  if (summary === null) {
    return releaseWaiting(
      {
        ...state,
        phase: "failed",
        taskId: null,
        errorText: MALFORMED_ANALYSIS_TEXT,
      },
      false,
    );
  }
  // A completed analysis stored new results, so the report is requested again.
  return releaseWaiting(
    { ...state, phase: summary.status, taskId: null, summary },
    summary.status === "completed",
  );
}

/** Leave `starting` for `phase` and apply the buffered task ends in arrival order. */
function leaveStarting(
  state: GroceryState,
  next: Partial<GroceryState>,
): GroceryState {
  let result: GroceryState = { ...state, ...next, buffered: [] };
  // Each buffered end is applied as if it had arrived after the response.
  for (const finished of state.buffered) {
    result = applyTaskFinished(result, finished);
  }
  return result;
}

/**
 * Record the first answer of a start-up read. The analysis is started only when both
 * start-up reads were answered, so that its task cannot make the sidecar busy while a
 * read of this view, or of a view that opened before it, is still unanswered.
 *
 * @param state The state after the answer itself was applied.
 * @param answered The start-up read that was answered.
 * @returns The state with the answer recorded; `starting` with one analysis request when both are recorded.
 */
function recordStartupAnswer(
  state: GroceryState,
  answered: "reportAnswered" | "overridesAnswered",
): GroceryState {
  const next: GroceryState = { ...state, [answered]: true };
  if (
    next.phase !== "opening" ||
    !next.reportAnswered ||
    !next.overridesAnswered
  ) {
    return next;
  }
  return {
    ...next,
    phase: "starting",
    analysisRequests: next.analysisRequests + 1,
  };
}

/** Handle `analysis_rejected`: wait for a task end after a busy answer; otherwise fail. */
function applyAnalysisRejected(
  state: GroceryState,
  error: GroceryError,
): GroceryState {
  if (state.phase !== "starting") {
    return state;
  }
  // A busy answer is not an error: the start is sent again when a task ends.
  return error.code === CODE_BUSY
    ? leaveStarting(state, { phase: "waiting" })
    : leaveStarting(state, {
        phase: "failed",
        errorText: describeError(error),
      });
}

/** Handle `status_changed`: open the view on the first ready status; fail a running analysis on fatal. */
function applyStatus(
  state: GroceryState,
  status: GroceryServiceStatus,
): GroceryState {
  if (status === "ready" && state.phase === "idle") {
    // The view opens once: one report request and one override status request. The
    // analysis is started when both are answered.
    return {
      ...state,
      status,
      phase: "opening",
      reportRequests: state.reportRequests + 1,
      overridesRequests: state.overridesRequests + 1,
    };
  }
  if (status === "fatal" && state.phase === "running") {
    return {
      ...state,
      status,
      phase: "failed",
      taskId: null,
      errorText: FATAL_TEXT,
    };
  }
  return { ...state, status };
}

/**
 * The reducer of the grocery report view.
 *
 * @param state The current state.
 * @param action The action.
 * @returns The next state; the same object when the action does not apply.
 */
export function groceryReducer(
  state: GroceryState,
  action: GroceryAction,
): GroceryState {
  switch (action.type) {
    case "status_changed":
      return applyStatus(state, action.status);
    case "analysis_started":
      return state.phase === "starting"
        ? leaveStarting(state, { phase: "running", taskId: action.taskId })
        : state;
    case "analysis_rejected":
      return applyAnalysisRejected(state, action.error);
    case "task_finished":
      return applyTaskFinished(state, action.finished);
    case "report_loaded":
      return recordStartupAnswer(
        { ...state, report: action.report },
        "reportAnswered",
      );
    case "report_failed":
      // A busy answer is not an error: the request is sent again when the task ends.
      return recordStartupAnswer(
        action.error.code === CODE_BUSY
          ? { ...state, reportWaiting: true }
          : { ...state, errorText: describeError(action.error) },
        "reportAnswered",
      );
    case "overrides_loaded":
      return recordStartupAnswer(
        { ...state, overrides: action.overrides },
        "overridesAnswered",
      );
    case "overrides_failed":
      return recordStartupAnswer(
        action.error.code === CODE_BUSY
          ? { ...state, overridesWaiting: true }
          : { ...state, errorText: describeError(action.error) },
        "overridesAnswered",
      );
    case "correction_submitted":
      return { ...state, correcting: action.description, notice: null };
    case "correction_done":
      return {
        ...state,
        correcting: null,
        errorText: null,
        notice: action.outcome.applied
          ? CORRECTION_APPLIED_TEXT
          : CORRECTION_UNCHANGED_TEXT,
      };
    case "correction_failed":
      return {
        ...state,
        correcting: null,
        errorText: describeError(action.error),
      };
  }
}
