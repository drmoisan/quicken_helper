/**
 * Type-only ports of the main process. Logic modules depend on these interfaces, and the
 * thin entry file `index.ts` supplies the Node and Electron implementations, so every
 * logic module is testable with fakes and never touches timers, processes, or dialogs.
 */
import type { Clock } from "../shared/clock";

export type { Clock };

/** A scheduled callback that can be cancelled before it runs. */
export interface TimerHandle {
  /** Cancel the callback; cancelling twice or after it ran has no effect. */
  cancel(): void;
}

/** Scheduler of one-shot callbacks. Production code never reads the global timers. */
export interface Timers {
  /** Run `callback` once after `delayMs` milliseconds. */
  schedule(callback: () => void, delayMs: number): TimerHandle;
}

/** Structured details attached to a log entry. */
export type LogDetails = Readonly<Record<string, unknown>>;

/** Leveled logger. */
export interface Logger {
  debug(message: string, details?: LogDetails): void;
  info(message: string, details?: LogDetails): void;
  warn(message: string, details?: LogDetails): void;
  error(message: string, details?: LogDetails): void;
}

/** The readable side of a child process stream, read as UTF-8 text. */
export interface ReadableStreamLike {
  setEncoding(encoding: "utf8"): unknown;
  on(event: "data", listener: (chunk: string) => void): unknown;
}

/** The writable standard input of a child process. */
export interface WritableStreamLike {
  write(chunk: string): boolean;
  end(): unknown;
  on(event: "error", listener: (error: Error) => void): unknown;
}

/** The subset of a Node child process the lifecycle uses. */
export interface ChildProcessLike {
  readonly stdin: WritableStreamLike;
  readonly stdout: ReadableStreamLike;
  readonly stderr: ReadableStreamLike;
  on(
    event: "exit",
    listener: (code: number | null, signal: string | null) => void,
  ): unknown;
  on(event: "error", listener: (error: Error) => void): unknown;
  kill(): boolean;
}

/** Options passed to the process spawner. */
export interface SpawnOptions {
  readonly cwd: string;
  readonly windowsHide: boolean;
  readonly shell: false;
}

/** Why the sidecar command could not be resolved; neither recovers by restarting. */
export type CommandResolutionError =
  "sidecar_not_packaged" | "python_not_resolved";

/** The resolved sidecar command, or the reason it could not be resolved. */
export type SidecarCommandResolution =
  | {
      readonly ok: true;
      readonly command: string;
      readonly args: readonly string[];
      readonly options: SpawnOptions;
    }
  | {
      readonly ok: false;
      readonly error: CommandResolutionError;
      readonly detail: string;
    };

/** Start a child process; may throw synchronously when the process cannot start. */
export type SpawnProcess = (
  command: string,
  args: readonly string[],
  options: SpawnOptions,
) => ChildProcessLike;

/** A file-type filter in the shape Electron dialogs accept. */
export interface DialogFileFilter {
  name: string;
  extensions: string[];
}

/** Open-dialog options in the shape of Electron `OpenDialogOptions`. */
export interface OpenDialogRequest {
  title?: string;
  defaultPath?: string;
  filters?: DialogFileFilter[];
  properties: ("openFile" | "multiSelections")[];
}

/** Save-dialog options in the shape of Electron `SaveDialogOptions`. */
export interface SaveDialogRequest {
  title?: string;
  defaultPath?: string;
  filters?: DialogFileFilter[];
}

/** The parts of an Electron `IpcMainInvokeEvent` the sender check reads. */
export interface IpcInvokeEventLike {
  readonly sender: unknown;
  readonly senderFrame: { readonly url: string } | null;
}

/** A handler registered for one renderer-to-main channel. */
export type IpcInvokeHandler = (
  event: IpcInvokeEventLike,
  ...args: unknown[]
) => Promise<unknown>;

/** The part of Electron `ipcMain` the handlers use. */
export interface IpcMainLike {
  handle(channel: string, handler: IpcInvokeHandler): void;
}

/** The part of Electron `webContents.debugger` the retailer capture uses (spec D1). */
export interface DebuggerLike {
  attach(protocolVersion?: string): void;
  detach(): void;
  isAttached(): boolean;
  /** Send a DevTools protocol command; resolves with the command result. */
  sendCommand(
    method: string,
    params?: Record<string, unknown>,
  ): Promise<unknown>;
  on(
    event: "message",
    listener: (event: unknown, method: string, params: unknown) => void,
  ): unknown;
  on(
    event: "detach",
    listener: (event: unknown, reason: string) => void,
  ): unknown;
}

/** The part of a retailer window `webContents` the sync engine uses. */
export interface RetailerWebContentsLike {
  readonly debugger: DebuggerLike;
  loadURL(url: string): Promise<void>;
  /** The current main-frame URL. */
  getURL(): string;
  /** Insert text into the focused element, as typing would. */
  insertText(text: string): Promise<void>;
  /** Run constant script source in an isolated world and resolve with its value. */
  executeJavaScriptInIsolatedWorld(
    worldId: number,
    scripts: { code: string }[],
  ): Promise<unknown>;
  focus(): void;
  /** Present on Electron `webContents`; the sync engine never calls it. */
  sendInputEvent(event: unknown): void;
}

/** The part of a hidden retailer `BrowserWindow` the sync engine uses. */
export interface RetailerWindowLike {
  readonly webContents: RetailerWebContentsLike;
  show(): void;
  hide(): void;
  isVisible(): boolean;
}

/** The part of an Electron retailer `session` whose permission handlers are set. */
export interface RetailerSessionLike {
  setPermissionRequestHandler(
    handler: (
      webContents: unknown,
      permission: string,
      callback: (granted: boolean) => void,
    ) => void,
  ): void;
  setPermissionCheckHandler(
    handler: (webContents: unknown, permission: string) => boolean,
  ): void;
}

/** File dialogs, implemented over Electron `dialog` for the main window. */
export interface DialogPort {
  showOpenDialog(
    request: OpenDialogRequest,
  ): Promise<{ canceled: boolean; filePaths: string[] }>;
  showSaveDialog(
    request: SaveDialogRequest,
  ): Promise<{ canceled: boolean; filePath?: string }>;
}
