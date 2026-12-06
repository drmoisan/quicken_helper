import type {
  GroceryAnalysisRunParams,
  GroceryCorrectParams,
  GroceryCorrectResult,
  GroceryDateRange,
  GroceryListsResult,
  GroceryOverridesResult,
  GroceryReportResult,
} from "../../shared/protocol/v1-grocery";

/** The sidecar status as the grocery report view sees it. */
export type GroceryServiceStatus = "starting" | "ready" | "fatal";

/** An error of a request or of a failed task. */
export interface GroceryError {
  readonly code: number;
  readonly message: string;
  readonly data?: unknown;
}

/** The outcome of a request: a validated result or an error, never a rejection. */
export type GroceryOutcome<T> =
  | { readonly ok: true; readonly result: T }
  | { readonly ok: false; readonly error: GroceryError };

/** A `task.finished` notification as the view receives it. */
export interface GroceryTaskFinished {
  readonly taskId: string;
  readonly outcome: "succeeded" | "failed" | "cancelled";
  /** The unvalidated result of a succeeded task. */
  readonly result?: unknown;
  /** The error of a failed or cancelled task. */
  readonly error?: GroceryError;
}

/**
 * The narrow interface through which the grocery report view reaches the sidecar. Every
 * result is validated by the adapter before the view receives it.
 */
export interface GroceryApi {
  /** Start `grocery.analysis.run`; the result is the task id. */
  readonly runAnalysis: (
    params: GroceryAnalysisRunParams,
  ) => Promise<GroceryOutcome<string>>;
  readonly getReport: (
    params: GroceryDateRange,
  ) => Promise<GroceryOutcome<GroceryReportResult>>;
  readonly getLists: () => Promise<GroceryOutcome<GroceryListsResult>>;
  readonly correct: (
    params: GroceryCorrectParams,
  ) => Promise<GroceryOutcome<GroceryCorrectResult>>;
  readonly getOverrideStatus: () => Promise<
    GroceryOutcome<GroceryOverridesResult>
  >;
  /** Subscribe to the end of every task, of this view or of another. */
  readonly onTaskFinished: (
    listener: (finished: GroceryTaskFinished) => void,
  ) => () => void;
  readonly getStatus: () => Promise<GroceryServiceStatus>;
  readonly onStatusChange: (
    listener: (status: GroceryServiceStatus) => void,
  ) => () => void;
}
