import type {
  InvokeOutcome,
  ProtocolNotification,
  QuickenHelperApi,
  SidecarStatus,
} from "../shared/ipc/bridge-api";
import {
  CHANNEL_GET_STATUS,
  CHANNEL_INVOKE,
  CHANNEL_NOTIFICATION,
  CHANNEL_OPEN_FILE,
  CHANNEL_RETAILER_SYNC,
  CHANNEL_RETAILER_SYNC_STATUS,
  CHANNEL_SAVE_FILE,
  CHANNEL_STATUS,
} from "../shared/ipc/channels";
import { isJsonObject } from "../shared/protocol/json-rpc";
import {
  isRetailerSyncCommand,
  isRetailerSyncStatus,
  type RetailerSyncCommand,
  type RetailerSyncStatus,
} from "../shared/retailer-sync/sync-command";

/**
 * A listener as `ipcRenderer.on` calls it: the IPC event, which the bridge never passes
 * on, then the payload.
 */
export type BridgeListener = (event: unknown, value: unknown) => void;

/** The `ipcRenderer` members the bridge uses; Electron `ipcRenderer` satisfies it. */
export interface BridgeIpc {
  invoke(channel: string, ...args: unknown[]): Promise<unknown>;
  on(channel: string, listener: BridgeListener): unknown;
  removeListener(channel: string, listener: BridgeListener): unknown;
}

/** The states a SidecarStatus may carry. */
const STATUS_STATES: ReadonlySet<unknown> = new Set([
  "stopped",
  "stopping",
  "starting",
  "handshaking",
  "ready",
  "degraded",
  "restarting",
  "fatal",
]);

/** The notification names the main process forwards. */
const NOTIFICATION_METHODS: ReadonlySet<unknown> = new Set([
  "task.progress",
  "task.finished",
]);

/** Return true for a value shaped as an InvokeOutcome. */
function isInvokeOutcome(value: unknown): value is InvokeOutcome<unknown> {
  if (!isJsonObject(value)) {
    return false;
  }
  if (value.ok === true) {
    return "result" in value;
  }
  return (
    value.ok === false &&
    isJsonObject(value.error) &&
    typeof value.error.code === "number" &&
    typeof value.error.message === "string"
  );
}

/** Return true for a value whose `state` is a SidecarStatus state. */
function isSidecarStatus(value: unknown): value is SidecarStatus {
  return isJsonObject(value) && STATUS_STATES.has(value.state);
}

/** Return true for a forwarded notification: a v1 name and object params. */
function isProtocolNotification(value: unknown): value is ProtocolNotification {
  return (
    isJsonObject(value) &&
    NOTIFICATION_METHODS.has(value.method) &&
    isJsonObject(value.params)
  );
}

/** Return true for null or an array of strings. */
function isPathListOrNull(value: unknown): value is string[] | null {
  return (
    value === null ||
    (Array.isArray(value) && value.every((item) => typeof item === "string"))
  );
}

/** Return true for null or a string. */
function isPathOrNull(value: unknown): value is string | null {
  return value === null || typeof value === "string";
}

/**
 * Invoke `channel` and unwrap its outcome: resolve to `result` when `ok` is true, reject
 * with `<channel> failed with code <code>: <message>` when `ok` is false (only the message
 * crosses the context bridge), and reject when the reply does not have the expected shape.
 */
async function invokeAndUnwrap<T>(
  ipc: BridgeIpc,
  channel: string,
  isResult: (value: unknown) => value is T,
  ...args: unknown[]
): Promise<T> {
  const outcome = await ipc.invoke(channel, ...args);
  if (!isInvokeOutcome(outcome)) {
    throw new Error(`${channel} returned a malformed reply.`);
  }
  if (!outcome.ok) {
    throw new Error(
      `${channel} failed with code ${String(outcome.error.code)}: ${outcome.error.message}`,
    );
  }
  if (!isResult(outcome.result)) {
    throw new Error(`${channel} returned a malformed result.`);
  }
  return outcome.result;
}

/**
 * Listen on `channel` through a wrapper that passes only the payload, and only when it has
 * the expected shape; the returned function removes the same wrapper.
 */
function subscribe<T>(
  ipc: BridgeIpc,
  channel: string,
  isPayload: (value: unknown) => value is T,
  listener: (value: T) => void,
): () => void {
  const wrapper: BridgeListener = (_event, value) => {
    if (isPayload(value)) {
      listener(value);
    }
  };
  ipc.on(channel, wrapper);
  return () => {
    ipc.removeListener(channel, wrapper);
  };
}

/**
 * Send a retailer sync command. A command that fails the shape guard rejects before any IPC
 * call; a reply that is not an outcome, or a successful outcome whose result is not a
 * status, rejects; a failed outcome resolves unchanged so the renderer can read its code.
 */
async function sendRetailerSync(
  ipc: BridgeIpc,
  command: RetailerSyncCommand,
): Promise<InvokeOutcome<RetailerSyncStatus>> {
  // The renderer is untrusted input to the bridge, so the type does not prove the shape.
  if (!isRetailerSyncCommand(command)) {
    throw new Error(`${CHANNEL_RETAILER_SYNC} rejected a malformed command.`);
  }
  const outcome = await ipc.invoke(CHANNEL_RETAILER_SYNC, command);
  if (!isInvokeOutcome(outcome)) {
    throw new Error(`${CHANNEL_RETAILER_SYNC} returned a malformed reply.`);
  }
  if (!outcome.ok) {
    return outcome;
  }
  if (!isRetailerSyncStatus(outcome.result)) {
    throw new Error(`${CHANNEL_RETAILER_SYNC} returned a malformed result.`);
  }
  return { ok: true, result: outcome.result };
}

/**
 * Create the `window.quickenHelper` object over `ipcRenderer` (decision 7). It has exactly
 * eight members and passes no IPC event or Electron object to the renderer.
 *
 * @param ipc The `ipcRenderer` port.
 * @returns The bridge API.
 */
export function createBridge(ipc: BridgeIpc): QuickenHelperApi {
  return {
    invoke: async (method, params) => {
      const outcome = await ipc.invoke(CHANNEL_INVOKE, method, params);
      if (!isInvokeOutcome(outcome)) {
        throw new Error(`${CHANNEL_INVOKE} returned a malformed reply.`);
      }
      return outcome;
    },
    onNotification: (listener) =>
      subscribe(ipc, CHANNEL_NOTIFICATION, isProtocolNotification, listener),
    onStatus: (listener) =>
      subscribe(ipc, CHANNEL_STATUS, isSidecarStatus, listener),
    getStatus: () => invokeAndUnwrap(ipc, CHANNEL_GET_STATUS, isSidecarStatus),
    openFile: (options) =>
      invokeAndUnwrap(ipc, CHANNEL_OPEN_FILE, isPathListOrNull, options),
    saveFile: (options) =>
      invokeAndUnwrap(ipc, CHANNEL_SAVE_FILE, isPathOrNull, options),
    retailerSync: (command) => sendRetailerSync(ipc, command),
    onRetailerSyncStatus: (listener) =>
      subscribe(
        ipc,
        CHANNEL_RETAILER_SYNC_STATUS,
        isRetailerSyncStatus,
        listener,
      ),
  };
}
