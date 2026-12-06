import { useEffect, useReducer, type JSX } from "react";

import type {
  GroceryAnalysisFinishedResult,
  GroceryBuckets,
  GroceryClassification,
  GroceryCorrectParams,
} from "../../shared/protocol/v1-grocery";
import type { GroceryApi, GroceryServiceStatus } from "./groceryApi";
import {
  FATAL_TEXT,
  groceryReducer,
  INITIAL_STATE,
  type GroceryAction,
} from "./groceryState";
import { GroceryTransactionRows } from "./GroceryTransactionRows";
import { OverrideStatusPanel } from "./OverrideStatusPanel";

/** User-facing text for the `starting` status. */
export const STARTING_TEXT = "Waiting for the grocery service...";
/** User-facing text while the analysis is being started or is running. */
export const ANALYZING_TEXT = "Analyzing grocery purchases...";
/** User-facing text when `grocery.analysis_enabled` is off. */
export const ANALYSIS_OFF_TEXT =
  "Grocery analysis is turned off. Turn on grocery analysis in the settings to analyze purchases.";

type Dispatch = (action: GroceryAction) => void;

/** Properties of the grocery report view. */
export interface GroceryReportViewProps {
  /** The narrow interface to the sidecar. */
  readonly api: GroceryApi;
}

/** Start the analysis and dispatch the task id or the rejection. */
async function startAnalysis(
  api: GroceryApi,
  dispatch: Dispatch,
): Promise<void> {
  const outcome = await api.runAnalysis({});
  dispatch(
    outcome.ok
      ? { type: "analysis_started", taskId: outcome.result }
      : { type: "analysis_rejected", error: outcome.error },
  );
}

/** Request the stored report and dispatch it or its error. */
async function loadReport(api: GroceryApi, dispatch: Dispatch): Promise<void> {
  const outcome = await api.getReport({});
  dispatch(
    outcome.ok
      ? { type: "report_loaded", report: outcome.result }
      : { type: "report_failed", error: outcome.error },
  );
}

/** Request the override table status and dispatch it or its error. */
async function loadOverrides(
  api: GroceryApi,
  dispatch: Dispatch,
): Promise<void> {
  const outcome = await api.getOverrideStatus();
  dispatch(
    outcome.ok
      ? { type: "overrides_loaded", overrides: outcome.result }
      : { type: "overrides_failed", error: outcome.error },
  );
}

/** Submit a correction and dispatch its outcome or its error. */
async function submitCorrection(
  api: GroceryApi,
  dispatch: Dispatch,
  params: GroceryCorrectParams,
): Promise<void> {
  const outcome = await api.correct(params);
  dispatch(
    outcome.ok
      ? { type: "correction_done", outcome: outcome.result }
      : { type: "correction_failed", error: outcome.error },
  );
}

/** Subscribe to task ends and status, and read the first status. */
function useGroceryEvents(api: GroceryApi, dispatch: Dispatch): void {
  useEffect(() => {
    const stopTasks = api.onTaskFinished((finished) => {
      dispatch({ type: "task_finished", finished });
    });
    const stopStatus = api.onStatusChange((status) => {
      dispatch({ type: "status_changed", status });
    });
    let disposed = false;
    void api.getStatus().then((status) => {
      if (!disposed) {
        dispatch({ type: "status_changed", status });
      }
      return undefined;
    });
    return () => {
      disposed = true;
      stopTasks();
      stopStatus();
    };
  }, [api, dispatch]);
}

/**
 * Send one request per counter value of the state. The reducer counts the analysis
 * request only after the report request and the override status request of the open
 * were both answered, so the analysis task cannot make the sidecar busy while a
 * start-up read of this view or of an earlier view is unanswered. A busy answer to the
 * analysis start is counted again when a task ends.
 */
function useGroceryRequests(
  api: GroceryApi,
  dispatch: Dispatch,
  requests: {
    readonly report: number;
    readonly overrides: number;
    readonly analysis: number;
  },
): void {
  const { report, overrides, analysis } = requests;
  useEffect(() => {
    if (report > 0) {
      void loadReport(api, dispatch);
    }
  }, [api, dispatch, report]);
  useEffect(() => {
    if (overrides > 0) {
      void loadOverrides(api, dispatch);
    }
  }, [api, dispatch, overrides]);
  useEffect(() => {
    if (analysis > 0) {
      void startAnalysis(api, dispatch);
    }
  }, [api, dispatch, analysis]);
}

/** Return the text of a status that blocks the view, or null when the sidecar is ready. */
function describeStatus(status: GroceryServiceStatus): string | null {
  if (status === "starting") {
    return STARTING_TEXT;
  }
  return status === "fatal" ? FATAL_TEXT : null;
}

/** Return the sentence that reports a completed analysis. */
function describeSummary(summary: GroceryAnalysisFinishedResult): string {
  return (
    `Analyzed ${String(summary.items_analyzed)} item(s) in ` +
    `${String(summary.transactions_analyzed)} transaction(s); ` +
    `${String(summary.flagged_count)} flagged for review; ` +
    `${String(summary.mismatch_count)} mismatch(es).`
  );
}

/**
 * The four totals of the report, each shown as the decimal string received.
 *
 * @param props The totals.
 * @returns The rendered description list.
 */
function Totals({ totals }: { readonly totals: GroceryBuckets }): JSX.Element {
  return (
    <dl aria-label="Grocery totals">
      <dt>Subtotal</dt>
      <dd>{totals.subtotal}</dd>
      <dt>Necessary</dt>
      <dd>{totals.necessary}</dd>
      <dt>Premium</dt>
      <dd>{totals.premium}</dd>
      <dt>Discretionary</dt>
      <dd>{totals.discretionary}</dd>
    </dl>
  );
}

/**
 * The grocery report view. When the sidecar is ready it starts one analysis, shows the
 * stored report and shows it again after the analysis ends, lets the user correct the
 * classification of an item, and shows the status of the baseline override table. It
 * reaches the sidecar only through `api`, and it has no export function.
 *
 * @param props The component properties.
 * @returns The rendered view.
 */
export function GroceryReportView({
  api,
}: GroceryReportViewProps): JSX.Element {
  const [state, dispatch] = useReducer(groceryReducer, INITIAL_STATE);
  useGroceryEvents(api, dispatch);
  useGroceryRequests(api, dispatch, {
    report: state.reportRequests,
    overrides: state.overridesRequests,
    analysis: state.analysisRequests,
  });

  // The `opening` and `waiting` phases show neither the analyzing text nor an alert.
  const analyzing = state.phase === "starting" || state.phase === "running";
  const statusText = describeStatus(state.status);
  const onCorrect = (
    description: string,
    classification: GroceryClassification,
  ): void => {
    dispatch({ type: "correction_submitted", description });
    void submitCorrection(api, dispatch, { description, classification });
  };

  return (
    <section aria-label="Grocery Report">
      <h2>Grocery Report</h2>
      {statusText === null ? null : <p>{statusText}</p>}
      {state.errorText === null ? null : <p role="alert">{state.errorText}</p>}
      {state.notice === null ? null : <p>{state.notice}</p>}
      {analyzing ? <p>{ANALYZING_TEXT}</p> : null}
      {state.phase === "disabled" ? <p>{ANALYSIS_OFF_TEXT}</p> : null}
      {state.summary !== null && state.summary.status === "completed" ? (
        <p>{describeSummary(state.summary)}</p>
      ) : null}
      {state.report === null ? null : (
        <>
          <Totals totals={state.report.totals} />
          <GroceryTransactionRows
            transactions={state.report.transactions}
            correctionDisabled={
              analyzing || state.correcting !== null || state.status !== "ready"
            }
            onCorrect={onCorrect}
          />
        </>
      )}
      <OverrideStatusPanel status={state.overrides} />
    </section>
  );
}
