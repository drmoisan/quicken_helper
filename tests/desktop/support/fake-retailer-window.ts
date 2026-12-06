import type {
  DebuggerLike,
  RetailerWebContentsLike,
  RetailerWindowLike,
} from "../../../desktop/main/ports";

type MessageListener = (
  event: unknown,
  method: string,
  params: unknown,
) => void;
type DetachListener = (event: unknown, reason: string) => void;

/** A recorded DevTools protocol command. */
export interface RecordedCommand {
  readonly method: string;
  readonly params: Record<string, unknown> | undefined;
}

/**
 * Fake `webContents.debugger`: records commands, answers `Network.getResponseBody` from a
 * body table, and lets a test emit protocol messages and a detach.
 */
export class FakeDebugger implements DebuggerLike {
  readonly commands: RecordedCommand[] = [];
  /** Body text per request identifier; a missing entry makes the body read fail. */
  readonly bodies = new Map<string, string>();
  attachError: Error | null = null;
  private attached = false;
  private readonly messageListeners: MessageListener[] = [];
  private readonly detachListeners: MessageListener[] = [];

  attach(): void {
    if (this.attachError !== null) {
      throw this.attachError;
    }
    this.attached = true;
  }

  detach(): void {
    this.attached = false;
  }

  isAttached(): boolean {
    return this.attached;
  }

  sendCommand(
    method: string,
    params?: Record<string, unknown>,
  ): Promise<unknown> {
    this.commands.push({ method, params });
    if (method !== "Network.getResponseBody") {
      return Promise.resolve({});
    }
    const requestId = params?.requestId;
    const body =
      typeof requestId === "string" ? this.bodies.get(requestId) : undefined;
    return body === undefined
      ? Promise.reject(new Error("No resource with given identifier found"))
      : Promise.resolve({ body, base64Encoded: false });
  }

  on(event: "message", listener: MessageListener): unknown;
  on(event: "detach", listener: DetachListener): unknown;
  on(
    event: "message" | "detach",
    listener: MessageListener | DetachListener,
  ): unknown {
    // A detach listener takes the first two of the message listener's parameters, so
    // both kinds are stored with the wider message signature and no type assertion.
    const stored: MessageListener = listener;
    if (event === "message") {
      this.messageListeners.push(stored);
    } else {
      this.detachListeners.push(stored);
    }
    return this;
  }

  /** Deliver one protocol message to every listener. */
  emit(method: string, params: unknown): void {
    for (const listener of this.messageListeners) {
      listener({}, method, params);
    }
  }

  /** Detach and notify every listener, as DevTools opening would. */
  emitDetach(reason = "target closed"): void {
    this.attached = false;
    for (const listener of this.detachListeners) {
      listener({}, reason, undefined);
    }
  }

  /** Emit `responseReceived` and, unless told otherwise, `loadingFinished`. */
  respond(
    requestId: string,
    response: { url: string; status: number; mimeType: string },
    options: { type?: string; body?: string; finish?: boolean } = {},
  ): void {
    if (options.body !== undefined) {
      this.bodies.set(requestId, options.body);
    }
    this.emit("Network.responseReceived", {
      requestId,
      type: options.type ?? "XHR",
      response,
    });
    if (options.finish ?? true) {
      this.emit("Network.loadingFinished", { requestId });
    }
  }

  /** The request identifiers whose body was requested. */
  get bodyRequests(): string[] {
    return this.commands
      .filter((command) => command.method === "Network.getResponseBody")
      .map((command) => String(command.params?.requestId));
  }
}

/** Fake retailer `webContents` recording every navigation, input, and script call. */
export class FakeRetailerWebContents implements RetailerWebContentsLike {
  readonly debugger = new FakeDebugger();
  readonly loadedUrls: string[] = [];
  readonly insertedTexts: string[] = [];
  readonly scripts: string[] = [];
  readonly inputEvents: unknown[] = [];
  focusCount = 0;
  currentUrl = "about:blank";
  /** The value the isolated-world script resolves with. */
  scriptResult: unknown = { passwordInputs: 1, focused: true };
  /** When set, the next loadURL rejects with this error. */
  loadError: Error | null = null;

  loadURL(url: string): Promise<void> {
    this.loadedUrls.push(url);
    this.currentUrl = url;
    const error = this.loadError;
    this.loadError = null;
    return error === null ? Promise.resolve() : Promise.reject(error);
  }

  getURL(): string {
    return this.currentUrl;
  }

  insertText(text: string): Promise<void> {
    this.insertedTexts.push(text);
    return Promise.resolve();
  }

  executeJavaScriptInIsolatedWorld(
    _worldId: number,
    scripts: { code: string }[],
  ): Promise<unknown> {
    for (const script of scripts) {
      this.scripts.push(script.code);
    }
    return Promise.resolve(this.scriptResult);
  }

  focus(): void {
    this.focusCount += 1;
  }

  sendInputEvent(event: unknown): void {
    this.inputEvents.push(event);
  }
}

/** Fake hidden retailer `BrowserWindow`. */
export class FakeRetailerWindow implements RetailerWindowLike {
  readonly webContents = new FakeRetailerWebContents();
  visible = false;
  showCount = 0;
  hideCount = 0;

  show(): void {
    this.visible = true;
    this.showCount += 1;
  }

  hide(): void {
    this.visible = false;
    this.hideCount += 1;
  }

  isVisible(): boolean {
    return this.visible;
  }
}
