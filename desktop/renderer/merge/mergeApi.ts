import {
  createContext,
  createElement,
  useContext,
  useSyncExternalStore,
  type JSX,
  type ReactNode,
} from "react";

import type {
  InvokeOutcome,
  OpenFileOptions,
  ProtocolNotification,
  QuickenHelperApi,
  SaveFileOptions,
} from "../../shared/ipc/bridge-api";
import type { RendererMethod } from "../../shared/ipc/channels";
import { ErrorCode, type MethodMap } from "../../shared/protocol/v1-methods";
import type { StatusSnapshot } from "../api/sidecar-status-store";

/** A reactive source of the sidecar status, in the shape `useSyncExternalStore` consumes. */
export interface MergeStatusSource {
  readonly subscribe: (onChange: () => void) => () => void;
  readonly getSnapshot: () => StatusSnapshot | null;
}

/**
 * The narrow port the Merge views use (MD2). The shell bridge satisfies every member but
 * `status`, which the application root supplies from the shell's status store.
 */
export interface MergeApi {
  /** Call a protocol method; resolves `{ ok: false, error }` for a D4 error. */
  readonly invoke: (
    method: RendererMethod,
    params: unknown,
  ) => Promise<InvokeOutcome<unknown>>;
  /** Listen for notifications; returns an unsubscribe function, or nothing (MD18). */
  readonly onNotification: (
    listener: (notification: ProtocolNotification) => void,
  ) => (() => void) | undefined;
  /** Show an open-file dialog; resolves the chosen paths or null when cancelled. */
  readonly openFile: (
    options: OpenFileOptions,
  ) => Promise<readonly string[] | null>;
  /** Show a save-file dialog; resolves the chosen path or null when cancelled. */
  readonly saveFile: (options: SaveFileOptions) => Promise<string | null>;
  /** The current sidecar status. */
  readonly status: MergeStatusSource;
}

/** The sidecar state the views read; `connecting` stands for no status yet. */
export type MergeSidecarState = StatusSnapshot["state"] | "connecting";

/**
 * Build the port over the preload bridge and the shell's status store (MD19).
 *
 * @param bridge The preload bridge.
 * @param status The status store the shell already owns.
 * @returns The port.
 */
export function createMergeApi(
  bridge: QuickenHelperApi,
  status: MergeStatusSource,
): MergeApi {
  return {
    invoke: (method, params) => bridge.invoke(method, params),
    onNotification: (listener) => bridge.onNotification(listener),
    openFile: (options) => bridge.openFile(options),
    saveFile: (options) => bridge.saveFile(options),
    status,
  };
}

/**
 * Call a protocol method with typed parameters and result. The result is not re-validated:
 * the sidecar results are pinned to the v1 schemas by the contract tests. A rejected call,
 * which the bridge contract excludes, resolves as internal error -32603.
 *
 * @param api The port.
 * @param method The method name.
 * @param params The method parameters.
 * @returns The outcome of the call.
 */
export function callMethod<M extends RendererMethod>(
  api: MergeApi,
  method: M,
  params: MethodMap[M]["params"],
): Promise<InvokeOutcome<MethodMap[M]["result"]>>;
export function callMethod(
  api: MergeApi,
  method: RendererMethod,
  params: unknown,
): Promise<InvokeOutcome<unknown>> {
  return api
    .invoke(method, params)
    .catch((error: unknown): InvokeOutcome<unknown> => ({
      ok: false,
      error: {
        code: ErrorCode.internalError,
        message: error instanceof Error ? error.message : String(error),
      },
    }));
}

const MergeApiContext = createContext<MergeApi | null>(null);

/** Properties of MergeApiProvider. */
export interface MergeApiProviderProps {
  readonly api: MergeApi;
  readonly children?: ReactNode;
}

/**
 * Supply the port to the Merge views below it.
 *
 * @param props The port and the children.
 * @returns The provider element.
 */
export function MergeApiProvider({
  api,
  children,
}: MergeApiProviderProps): JSX.Element {
  return createElement(MergeApiContext, { value: api }, children);
}

/**
 * Return the port of the nearest MergeApiProvider.
 *
 * @returns The port.
 * @throws Error when no provider is above the calling component.
 */
export function useMergeApi(): MergeApi {
  const port = useContext(MergeApiContext);
  if (port === null) {
    throw new Error("useMergeApi must be called inside a MergeApiProvider.");
  }
  return port;
}

/**
 * Return the current sidecar state and re-render when it changes.
 *
 * @returns The state, or `connecting` before the first status arrives.
 */
export function useMergeStatus(): MergeSidecarState {
  const { status } = useMergeApi();
  const snapshot = useSyncExternalStore(status.subscribe, status.getSnapshot);
  return snapshot === null ? "connecting" : snapshot.state;
}
