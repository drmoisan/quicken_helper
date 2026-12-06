import type {
  ProtocolNotification,
  QuickenHelperApi,
  SidecarStatus,
} from "../../shared/ipc/bridge-api";
import type {
  ProbeApi,
  ProbeInvokeOutcome,
  ProbeNotification,
  ProbeServiceStatus,
} from "./probeApi";

/** The message of the outcome that replaces a rejected bridge call. */
export const REQUEST_NOT_SENT_MESSAGE = "The probe request could not be sent.";

/** Map a bridge status to the three statuses of the view. */
function mapStatus(status: SidecarStatus): ProbeServiceStatus {
  if (status.state === "ready" || status.state === "degraded") {
    return "ready";
  }
  return status.state === "fatal" ? "fatal" : "starting";
}

/** Map a bridge notification to the notification of the view. */
function mapNotification(
  notification: ProtocolNotification,
): ProbeNotification {
  if (notification.method === "task.progress") {
    const { task_id: taskId, fraction, message } = notification.params;
    return { kind: "progress", taskId, fraction, message };
  }
  const params = notification.params;
  if (params.outcome === "succeeded") {
    return {
      kind: "finished",
      taskId: params.task_id,
      outcome: "succeeded",
      result: params.result,
    };
  }
  return {
    kind: "finished",
    taskId: params.task_id,
    outcome: params.outcome,
    error: params.error,
  };
}

/**
 * Map the preload bridge to the narrow interface of the Probe view. This is the only
 * module of the view that knows the bridge. It uses the bridge members `invoke`,
 * `onNotification`, `onStatus`, `getStatus`, `openFile`, and `saveFile` and no other.
 *
 * @param api The bridge object the shell exposes to the renderer.
 * @returns The interface the view consumes.
 */
export function createProbeApiAdapter(api: QuickenHelperApi): ProbeApi {
  return {
    invoke: (method, params) =>
      api.invoke(method, params).then(
        (outcome): ProbeInvokeOutcome => outcome,
        // A rejected bridge call is reported as an internal error, so the view never catches.
        (): ProbeInvokeOutcome => ({
          ok: false,
          error: { code: -32603, message: REQUEST_NOT_SENT_MESSAGE },
        }),
      ),
    onNotification: (listener) =>
      api.onNotification((notification) => {
        listener(mapNotification(notification));
      }),
    selectInputFile: async (options) => {
      const paths = await api.openFile(options);
      return paths?.[0] ?? null;
    },
    selectOutputFile: (options) => api.saveFile(options),
    getStatus: () =>
      api.getStatus().then(
        (status) => mapStatus(status),
        // A status that cannot be read is treated as an unavailable service.
        (): ProbeServiceStatus => "fatal",
      ),
    onStatusChange: (listener) =>
      api.onStatus((status) => {
        listener(mapStatus(status));
      }),
  };
}
