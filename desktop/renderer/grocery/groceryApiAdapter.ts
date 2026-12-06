import type {
  InvokeOutcome,
  QuickenHelperApi,
  SidecarStatus,
} from "../../shared/ipc/bridge-api";
import type {
  GroceryApi,
  GroceryOutcome,
  GroceryServiceStatus,
} from "./groceryApi";
import {
  readCorrection,
  readLists,
  readOverrideStatus,
  readReport,
  readTaskId,
} from "./groceryResults";

/** The message of the outcome that replaces a rejected bridge call. */
export const REQUEST_NOT_SENT_MESSAGE =
  "The grocery request could not be sent.";
/** The message of the outcome that replaces a result that fails validation. */
export const MALFORMED_RESULT_MESSAGE =
  "The grocery service returned a result that cannot be read.";

const CODE_INTERNAL_ERROR = -32603;

/** The grocery methods the adapter invokes. */
type GroceryMethod =
  | "grocery.analysis.run"
  | "grocery.report.get"
  | "grocery.lists.get"
  | "grocery.lists.correct"
  | "grocery.overrides.status";

/** Map a bridge status to the three statuses of the view. */
function mapStatus(status: SidecarStatus): GroceryServiceStatus {
  if (status.state === "ready" || status.state === "degraded") {
    return "ready";
  }
  return status.state === "fatal" ? "fatal" : "starting";
}

/**
 * Invoke a grocery method and validate its result.
 *
 * @param api The preload bridge.
 * @param method The method name.
 * @param params The method params.
 * @param read The reader that validates the result.
 * @returns The validated result, the error of the response, or a -32603 error when the
 *   call was rejected or the result fails validation.
 */
async function request<T>(
  api: QuickenHelperApi,
  method: GroceryMethod,
  params: unknown,
  read: (result: unknown) => T | null,
): Promise<GroceryOutcome<T>> {
  const outcome = await api.invoke(method, params).then(
    (answered) => answered,
    // A rejected bridge call is reported as an internal error, so the view never catches.
    (): InvokeOutcome<unknown> => ({
      ok: false,
      error: { code: CODE_INTERNAL_ERROR, message: REQUEST_NOT_SENT_MESSAGE },
    }),
  );
  if (!outcome.ok) {
    return outcome;
  }
  const result = read(outcome.result);
  return result === null
    ? {
        ok: false,
        error: { code: CODE_INTERNAL_ERROR, message: MALFORMED_RESULT_MESSAGE },
      }
    : { ok: true, result };
}

/**
 * Map the preload bridge to the narrow interface of the grocery report view. This is the
 * only module of the view that knows the bridge. It uses the bridge members `invoke`,
 * `onNotification`, `onStatus`, and `getStatus` and no other.
 *
 * @param api The bridge object the shell exposes to the renderer.
 * @returns The interface the view consumes.
 */
export function createGroceryApiAdapter(api: QuickenHelperApi): GroceryApi {
  return {
    runAnalysis: (params) =>
      request(api, "grocery.analysis.run", params, readTaskId),
    getReport: (params) =>
      request(api, "grocery.report.get", params, readReport),
    getLists: () => request(api, "grocery.lists.get", {}, readLists),
    correct: (params) =>
      request(api, "grocery.lists.correct", params, readCorrection),
    getOverrideStatus: () =>
      request(api, "grocery.overrides.status", {}, readOverrideStatus),
    onTaskFinished: (listener) =>
      api.onNotification((notification) => {
        // Progress notifications are not shown by this view.
        if (notification.method !== "task.finished") {
          return;
        }
        const params = notification.params;
        listener(
          params.outcome === "succeeded"
            ? {
                taskId: params.task_id,
                outcome: "succeeded",
                result: params.result,
              }
            : {
                taskId: params.task_id,
                outcome: params.outcome,
                error: params.error,
              },
        );
      }),
    getStatus: () =>
      api.getStatus().then(
        (status) => mapStatus(status),
        // A status that cannot be read is treated as an unavailable service.
        (): GroceryServiceStatus => "fatal",
      ),
    onStatusChange: (listener) =>
      api.onStatus((status) => {
        listener(mapStatus(status));
      }),
  };
}
