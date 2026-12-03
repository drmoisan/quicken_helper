import type {
  ProtocolNotification,
  QuickenHelperApi,
  SidecarStatus,
} from "../../shared/ipc/bridge-api";
import type {
  ConvertApi,
  ConvertDialogOptions,
  ConvertNotification,
  ConvertServiceStatus,
} from "./convertApi";

/** Map a bridge status to the three statuses of the view. */
function mapStatus(status: SidecarStatus): ConvertServiceStatus {
  if (status.state === "ready" || status.state === "degraded") {
    return "ready";
  }
  return status.state === "fatal" ? "fatal" : "starting";
}

/** Map a bridge notification to the notification of the view. */
function mapNotification(
  notification: ProtocolNotification,
): ConvertNotification {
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

/** Return the dialog options the shell honors; the default extension is dropped. */
function shellDialogOptions(options: ConvertDialogOptions): {
  title: string;
  filters: ConvertDialogOptions["filters"];
} {
  return { title: options.title, filters: options.filters };
}

/**
 * Map the preload bridge to the narrow interface of the Convert view. This is the only
 * module that knows the shell client signature.
 *
 * @param api The bridge object the shell exposes to the renderer.
 * @returns The interface the view consumes.
 */
export function createConvertApiAdapter(api: QuickenHelperApi): ConvertApi {
  return {
    invoke: (method, params) => api.invoke(method, params),
    onNotification: (listener) =>
      api.onNotification((notification) => {
        listener(mapNotification(notification));
      }),
    selectInputFile: async (options) => {
      const paths = await api.openFile(shellDialogOptions(options));
      return paths?.[0] ?? null;
    },
    selectOutputFile: (options) => api.saveFile(shellDialogOptions(options)),
    getStatus: () =>
      api.getStatus().then(
        (status) => mapStatus(status),
        // A status that cannot be read is treated as an unavailable service.
        (): ConvertServiceStatus => "fatal",
      ),
    onStatusChange: (listener) =>
      api.onStatus((status) => {
        listener(mapStatus(status));
      }),
  };
}
