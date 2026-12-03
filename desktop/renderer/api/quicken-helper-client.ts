import type {
  InvokeOutcome,
  QuickenHelperApi,
} from "../../shared/ipc/bridge-api";
import type { RendererMethod } from "../../shared/ipc/channels";
import { isJsonObject } from "../../shared/protocol/json-rpc";
import type {
  MethodMap,
  NotificationMap,
} from "../../shared/protocol/v1-methods";

/** Return true when `value` has the six function members of QuickenHelperApi. */
function isQuickenHelperApi(value: unknown): value is QuickenHelperApi {
  return (
    isJsonObject(value) &&
    typeof value.invoke === "function" &&
    typeof value.onNotification === "function" &&
    typeof value.onStatus === "function" &&
    typeof value.getStatus === "function" &&
    typeof value.openFile === "function" &&
    typeof value.saveFile === "function"
  );
}

/**
 * Return true when the preload bridge is present on `globalObject`.
 *
 * @param globalObject The renderer global, normally `window`.
 * @returns Whether `globalObject.quickenHelper` is the bridge API.
 */
export function hasQuickenHelperApi(globalObject: unknown): boolean {
  return (
    isJsonObject(globalObject) && isQuickenHelperApi(globalObject.quickenHelper)
  );
}

/**
 * Return the preload bridge, failing fast when the renderer runs outside the shell.
 *
 * @param globalObject The renderer global, normally `window`.
 * @returns The bridge API.
 * @throws Error naming `window.quickenHelper` when the bridge is absent.
 */
export function getQuickenHelperApi(globalObject: unknown): QuickenHelperApi {
  const api = isJsonObject(globalObject)
    ? globalObject.quickenHelper
    : undefined;
  if (!isQuickenHelperApi(api)) {
    throw new Error(
      "window.quickenHelper is not available; the renderer must run in the desktop shell.",
    );
  }
  return api;
}

/** The typed result of `call` for method `M`. */
export type CallOutcome<M extends RendererMethod> = InvokeOutcome<
  MethodMap[M]["result"]
>;

/**
 * Typed renderer access to the bridge: protocol calls typed by MethodMap, notifications
 * narrowed by name, and the in-flight-task cancellation signal of `restarting`.
 */
export class QuickenHelperClient {
  constructor(private readonly api: QuickenHelperApi) {}

  /**
   * Call a renderer-allowed protocol method. The result type comes from MethodMap: the main
   * process returns the sidecar result unchanged, and the sidecar results are pinned to the
   * v1 schemas by the contract tests, so the result is not re-validated here.
   *
   * @param method The method name.
   * @param params The method parameters.
   * @returns The InvokeOutcome of the call.
   */
  call<M extends RendererMethod>(
    method: M,
    params: MethodMap[M]["params"],
  ): Promise<CallOutcome<M>>;
  call(
    method: RendererMethod,
    params: unknown,
  ): Promise<InvokeOutcome<unknown>> {
    return this.api.invoke(method, params);
  }

  /**
   * Listen for `task.progress` notifications.
   *
   * @param listener Receives the notification params.
   * @returns A function that stops listening.
   */
  onTaskProgress(
    listener: (params: NotificationMap["task.progress"]) => void,
  ): () => void {
    return this.api.onNotification((notification) => {
      if (notification.method === "task.progress") {
        listener(notification.params);
      }
    });
  }

  /**
   * Listen for `task.finished` notifications.
   *
   * @param listener Receives the notification params.
   * @returns A function that stops listening.
   */
  onTaskFinished(
    listener: (params: NotificationMap["task.finished"]) => void,
  ): () => void {
    return this.api.onNotification((notification) => {
      if (notification.method === "task.finished") {
        listener(notification.params);
      }
    });
  }

  /**
   * Call `listener` each time the sidecar status enters `restarting`: the in-flight tasks of
   * the lost process are cancelled, because their `task.finished` never arrives.
   *
   * @param listener Called once per entry into `restarting`.
   * @returns A function that stops listening.
   */
  onInFlightTasksCancelled(listener: () => void): () => void {
    let previousState: string | undefined;
    return this.api.onStatus((status) => {
      if (status.state === "restarting" && previousState !== "restarting") {
        listener();
      }
      previousState = status.state;
    });
  }
}
