import type { FileDialogs } from "../../../desktop/main/dialog-adapter";
import { registerIpcHandlers } from "../../../desktop/main/ipc-handlers";
import type {
  InvokeOutcome,
  SidecarStatus,
} from "../../../desktop/shared/ipc/bridge-api";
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

/** Registered handlers over fakes, with each collaborator observable. */
export interface IpcHarness {
  readonly ipcMain: FakeIpcMain;
  readonly request: jest.Mock;
  readonly getStatus: jest.Mock;
  readonly openFile: jest.Mock;
  readonly saveFile: jest.Mock;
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
  registerIpcHandlers({
    ipcMain,
    isTrustedSender: (event) =>
      event.sender === trustedWebContents &&
      event.senderFrame?.url === trustedUrl,
    client: { request },
    lifecycle: { getStatus },
    dialogs,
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
