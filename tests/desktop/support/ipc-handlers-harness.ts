import type { FileDialogs } from "../../../desktop/main/dialog-adapter";
import {
  registerIpcHandlers,
  type RetailerSyncControl,
} from "../../../desktop/main/ipc-handlers";
import type {
  InvokeOutcome,
  SidecarStatus,
} from "../../../desktop/shared/ipc/bridge-api";
import type { SyncRetailer } from "../../../desktop/shared/protocol/v1-methods";
import type { RetailerSyncStatus } from "../../../desktop/shared/retailer-sync/sync-command";
import {
  initialSyncState,
  reduceSync,
  type SyncEvent,
  type SyncState,
} from "../../../desktop/shared/retailer-sync/sync-state";
import { FakeIpcMain, fakeEvent } from "./fake-ipc-main";

/** The trusted main window and page of the handler tests. */
export const trustedWebContents = { id: "main-window" };
export const trustedUrl = "file:///app/dist/renderer/index.html";

/** A ready status. */
export const readyStatus: SidecarStatus = {
  state: "ready",
  protocolVersion: "1.0",
  sidecarVersion: "0.1.0",
};

/**
 * A fake retailer controller: it applies the real `reduceSync` to its own state, records
 * every dispatched event, and executes no effect.
 */
export class FakeRetailerController implements RetailerSyncControl {
  readonly events: SyncEvent[] = [];
  state: SyncState;

  constructor(
    readonly retailer: SyncRetailer,
    state: SyncState = initialSyncState,
  ) {
    this.state = state;
  }

  dispatch(event: SyncEvent): void {
    this.events.push(event);
    this.state = reduceSync(this.state, event).state;
  }

  get status(): RetailerSyncStatus {
    return { ...this.state, retailer: this.retailer };
  }
}

/** One fake controller per retailer. */
export interface FakeRetailerControllers {
  readonly target: FakeRetailerController;
  readonly walmart: FakeRetailerController;
}

/** Create a fresh fake controller per retailer, each in the initial idle state. */
export function createFakeRetailerControllers(): FakeRetailerControllers {
  return {
    target: new FakeRetailerController("target"),
    walmart: new FakeRetailerController("walmart"),
  };
}

/** Registered handlers over fakes, with each collaborator observable. */
export interface IpcHarness {
  readonly ipcMain: FakeIpcMain;
  readonly request: jest.Mock;
  readonly getStatus: jest.Mock;
  readonly openFile: jest.Mock;
  readonly saveFile: jest.Mock;
  readonly controllers: FakeRetailerControllers;
  /** Invoke `channel` as the trusted sender. */
  trusted(channel: string, ...args: unknown[]): Promise<unknown>;
  /** Invoke `channel` from another window. */
  untrusted(channel: string, ...args: unknown[]): Promise<unknown>;
}

/** Register the handlers over fakes; the lifecycle reports `status`. */
export function createIpcHarness(
  options: { status?: SidecarStatus; requestTimeoutMs?: number } = {},
): IpcHarness {
  const ipcMain = new FakeIpcMain();
  const request = jest.fn((): Promise<InvokeOutcome<unknown>> =>
    Promise.resolve({ ok: true, result: { task_id: "t" } }),
  );
  const getStatus = jest.fn(() => options.status ?? readyStatus);
  const openFile = jest.fn(() => Promise.resolve(["a.qif"]));
  const saveFile = jest.fn(() => Promise.resolve("out.qif"));
  const dialogs: FileDialogs = { openFile, saveFile };
  const controllers = createFakeRetailerControllers();
  registerIpcHandlers({
    ipcMain,
    isTrustedSender: (event) =>
      event.sender === trustedWebContents &&
      event.senderFrame?.url === trustedUrl,
    client: { request },
    lifecycle: { getStatus },
    dialogs,
    retailerControllers: controllers,
    ...(options.requestTimeoutMs === undefined
      ? {}
      : { requestTimeoutMs: options.requestTimeoutMs }),
  });
  return {
    ipcMain,
    request,
    getStatus,
    openFile,
    saveFile,
    controllers,
    trusted: (channel, ...args) =>
      ipcMain.invoke(
        channel,
        fakeEvent(trustedWebContents, trustedUrl),
        ...args,
      ),
    untrusted: (channel, ...args) =>
      ipcMain.invoke(channel, fakeEvent({ id: "other" }, trustedUrl), ...args),
  };
}
