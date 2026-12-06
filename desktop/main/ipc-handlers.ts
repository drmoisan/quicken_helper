import type { InvokeOutcome, SidecarStatus } from "../shared/ipc/bridge-api";
import {
  CHANNEL_GET_STATUS,
  CHANNEL_INVOKE,
  CHANNEL_OPEN_FILE,
  CHANNEL_RETAILER_SYNC,
  CHANNEL_SAVE_FILE,
  isAllowedMethod,
} from "../shared/ipc/channels";
import { isJsonObject } from "../shared/protocol/json-rpc";
import { ErrorCode, type SyncRetailer } from "../shared/protocol/v1-methods";
import {
  isRetailerSyncCommand,
  type RetailerSyncCommand,
  type RetailerSyncStatus,
  type SyncAction,
} from "../shared/retailer-sync/sync-command";
import type { SyncEvent } from "../shared/retailer-sync/sync-state";
import type { FileDialogs } from "./dialog-adapter";
import { errorOutcome, type RequestSender } from "./json-rpc-client";
import type { IpcInvokeEventLike, IpcMainLike } from "./ports";
import { DEFAULT_LIFECYCLE_CONFIG } from "./sidecar-lifecycle";

/** The part of a retailer sync controller that the IPC handler drives. */
export interface RetailerSyncControl {
  dispatch(event: SyncEvent): void;
  readonly status: RetailerSyncStatus;
}

/** Collaborators of registerIpcHandlers. */
export interface IpcHandlerDeps {
  readonly ipcMain: IpcMainLike;
  /** Spec decision 6: the main window `webContents` with the `index.html` frame URL. */
  readonly isTrustedSender: (event: IpcInvokeEventLike) => boolean;
  readonly client: RequestSender;
  readonly lifecycle: { getStatus(): SidecarStatus };
  readonly dialogs: FileDialogs;
  /** The sync controller of each retailer. */
  readonly retailerControllers: Readonly<
    Record<SyncRetailer, RetailerSyncControl>
  >;
  /** Timeout of renderer requests; defaults to `DEFAULT_LIFECYCLE_CONFIG.requestTimeoutMs`. */
  readonly requestTimeoutMs?: number;
}

/** The controller event of each command action; `get_status` changes nothing. */
const ACTION_EVENTS: ReadonlyMap<SyncAction, SyncEvent> = new Map<
  SyncAction,
  SyncEvent
>([
  ["start", { type: "sync_requested", origin: "user" }],
  ["cancel", { type: "cancel_requested" }],
  ["show_window", { type: "show_window_requested" }],
]);

/**
 * Apply a validated sync command to its retailer's controller and return the status after
 * the command. Only the named retailer's controller is touched.
 */
function applyRetailerCommand(
  controllers: Readonly<Record<SyncRetailer, RetailerSyncControl>>,
  command: RetailerSyncCommand,
): InvokeOutcome<RetailerSyncStatus> {
  const controller = controllers[command.retailer];
  const event = ACTION_EVENTS.get(command.action);
  if (event !== undefined) {
    controller.dispatch(event);
  }
  return { ok: true, result: controller.status };
}

/** The states in which the sidecar accepts renderer requests. */
const SERVING_STATES: ReadonlySet<SidecarStatus["state"]> = new Set([
  "ready",
  "degraded",
]);

/**
 * Run a handler body and turn an unexpected throw into a -32603 outcome, so every handler
 * resolves and never rejects (decision 1).
 */
async function settle<T>(
  body: () => Promise<InvokeOutcome<T>>,
): Promise<InvokeOutcome<T>> {
  try {
    return await body();
  } catch (error) {
    return errorOutcome(ErrorCode.internalError, {
      reason: "handler_failed",
      detail: error instanceof Error ? error.message : String(error),
    });
  }
}

/** Run a dialog and map a rejected dialog port to -32603 `dialog_failed`. */
async function runDialog<T>(
  dialog: () => Promise<T>,
): Promise<InvokeOutcome<T>> {
  try {
    return { ok: true, result: await dialog() };
  } catch (error) {
    return errorOutcome(ErrorCode.internalError, {
      reason: "dialog_failed",
      detail: error instanceof Error ? error.message : String(error),
    });
  }
}

/**
 * Register the handlers of exactly the five renderer-to-main channels (decision 18 and the
 * retailer sync channel).
 *
 * Every handler checks the sender first and resolves to an InvokeOutcome. CHANNEL_INVOKE
 * then checks, in order, the method allowlist (-32601), that params are a JSON object
 * (-32602), and that the sidecar is ready or degraded (-32002), before it forwards the
 * request and returns the client outcome unchanged. CHANNEL_RETAILER_SYNC checks the
 * command shape (-32602) before it drives the named retailer's controller.
 *
 * @param deps The ipcMain, sender check, request client, lifecycle, dialogs, retailer
 *   controllers, and timeout.
 */
export function registerIpcHandlers(deps: IpcHandlerDeps): void {
  const timeoutMs =
    deps.requestTimeoutMs ?? DEFAULT_LIFECYCLE_CONFIG.requestTimeoutMs;
  const untrusted = (): InvokeOutcome<never> =>
    errorOutcome(ErrorCode.invalidRequest, { reason: "untrusted_sender" });

  deps.ipcMain.handle(CHANNEL_INVOKE, (event, method, params) =>
    settle(async () => {
      // Order matters: the sender is checked before anything the sender supplied.
      if (!deps.isTrustedSender(event)) {
        return untrusted();
      }
      if (!isAllowedMethod(method)) {
        return errorOutcome(ErrorCode.methodNotFound);
      }
      if (!isJsonObject(params)) {
        return errorOutcome(ErrorCode.invalidParams);
      }
      const state = deps.lifecycle.getStatus().state;
      if (!SERVING_STATES.has(state)) {
        return errorOutcome(ErrorCode.invalidState, { state });
      }
      return deps.client.request(method, params, { timeoutMs });
    }),
  );

  deps.ipcMain.handle(CHANNEL_GET_STATUS, (event) =>
    settle(() =>
      Promise.resolve<InvokeOutcome<SidecarStatus>>(
        deps.isTrustedSender(event)
          ? { ok: true, result: deps.lifecycle.getStatus() }
          : untrusted(),
      ),
    ),
  );

  deps.ipcMain.handle(CHANNEL_OPEN_FILE, (event, options) =>
    settle(async () => {
      if (!deps.isTrustedSender(event)) {
        return untrusted();
      }
      if (!isJsonObject(options)) {
        return errorOutcome(ErrorCode.invalidParams);
      }
      return runDialog(() => deps.dialogs.openFile(options));
    }),
  );

  deps.ipcMain.handle(CHANNEL_SAVE_FILE, (event, options) =>
    settle(async () => {
      if (!deps.isTrustedSender(event)) {
        return untrusted();
      }
      if (!isJsonObject(options)) {
        return errorOutcome(ErrorCode.invalidParams);
      }
      return runDialog(() => deps.dialogs.saveFile(options));
    }),
  );

  deps.ipcMain.handle(CHANNEL_RETAILER_SYNC, (event, command) =>
    settle(() => {
      // Spec rule S5: the sender is checked before the payload, so a retailer window's
      // contents never reach a controller.
      if (!deps.isTrustedSender(event)) {
        return Promise.resolve(untrusted());
      }
      if (!isRetailerSyncCommand(command)) {
        return Promise.resolve(errorOutcome(ErrorCode.invalidParams));
      }
      return Promise.resolve(
        applyRetailerCommand(deps.retailerControllers, command),
      );
    }),
  );
}
