import path from "node:path";
import { pathToFileURL } from "node:url";

import type { BrowserWindowConstructorOptions } from "electron";

import { FakeChildProcess } from "../support/fake-child-process";
import { FakeIpcMain, fakeEvent } from "../support/fake-ipc-main";
import { FakeRetailerWebContents } from "../support/fake-retailer-window";
import { flushPromises } from "../support/fake-scheduler";
import { handshakeResult } from "../support/lifecycle-harness";
import {
  buildRetailerWindowOptions,
  denyPermissionCheck,
  denyPermissionRequest,
} from "../../../desktop/main/retailers/retailer-window-options";
import { buildWindowOptions } from "../../../desktop/main/window-options";
import {
  CHANNEL_GET_STATUS,
  CHANNEL_INVOKE,
  CHANNEL_NOTIFICATION,
  CHANNEL_OPEN_FILE,
  CHANNEL_RETAILER_SYNC,
  CHANNEL_RETAILER_SYNC_STATUS,
  CHANNEL_SAVE_FILE,
  CHANNEL_STATUS,
} from "../../../desktop/shared/ipc/channels";

type Listener = (...args: unknown[]) => void;

/** A fake retailer session that records its permission handlers. */
interface FakeSession {
  readonly partition: string;
  readonly setPermissionRequestHandler: jest.Mock<
    undefined,
    [PermissionRequestHandler]
  >;
  readonly setPermissionCheckHandler: jest.Mock<
    undefined,
    [PermissionCheckHandler]
  >;
}

type PermissionRequestHandler = (
  webContents: unknown,
  permission: string,
  callback: (granted: boolean) => void,
) => void;
type PermissionCheckHandler = (
  webContents: unknown,
  permission: string,
) => boolean;

/** Retailer `webContents` that also records `on` listeners and the window-open handler. */
class MockRetailerContents extends FakeRetailerWebContents {
  readonly listeners = new Map<string, Listener[]>();
  readonly setWindowOpenHandler = jest.fn<undefined, [() => unknown]>();

  on(event: string, listener: Listener): this {
    this.listeners.set(event, [...(this.listeners.get(event) ?? []), listener]);
    return this;
  }

  /** Call every listener of `event` with `args`. */
  fire(event: string, ...args: unknown[]): void {
    for (const listener of this.listeners.get(event) ?? []) {
      listener(...args);
    }
  }
}

/** One hidden retailer window the entry created. */
interface RetailerWindowRecord {
  readonly options: BrowserWindowConstructorOptions;
  readonly contents: MockRetailerContents;
  readonly windowListeners: Map<string, Listener>;
  readonly hide: jest.Mock<undefined, []>;
}
interface OpenResult {
  canceled: boolean;
  filePaths: string[];
}
interface SaveResult {
  canceled: boolean;
  filePath?: string;
}

/** The observable state behind the mocked `electron` and `node:child_process` modules. */
interface EntryFakes {
  readonly appListeners: Map<string, Listener>;
  readonly quit: jest.Mock<undefined, []>;
  readonly windowOptions: BrowserWindowConstructorOptions[];
  readonly loadFile: jest.Mock<Promise<void>, [string]>;
  readonly webContents: {
    on: jest.Mock<undefined, [string, Listener]>;
    setWindowOpenHandler: jest.Mock<undefined, [() => unknown]>;
    isDestroyed: () => boolean;
    send: jest.Mock<undefined, [string, unknown]>;
  };
  readonly showOpenDialog: jest.Mock<Promise<OpenResult>, unknown[]>;
  readonly showSaveDialog: jest.Mock<Promise<SaveResult>, unknown[]>;
  readonly ipcMain: FakeIpcMain;
  readonly spawn: jest.Mock<FakeChildProcess, unknown[]>;
  readonly children: FakeChildProcess[];
  readonly sessions: FakeSession[];
  readonly retailerWindows: RetailerWindowRecord[];
  /** The value the mocked `app.isPackaged` returns. */
  isPackaged: boolean;
  window: unknown;
  resolveReady: () => void;
  readonly ready: Promise<void>;
}

let mockFakes: EntryFakes;

/** Build fresh fakes; the `whenReady` promise resolves when the test calls resolveReady. */
function createFakes(): EntryFakes {
  let resolveReady: () => void = () => undefined;
  const ready = new Promise<void>((resolve) => {
    resolveReady = resolve;
  });
  const children: FakeChildProcess[] = [];
  return {
    appListeners: new Map(),
    quit: jest.fn<undefined, []>(),
    windowOptions: [],
    loadFile: jest.fn<Promise<void>, [string]>(() => Promise.resolve()),
    webContents: {
      on: jest.fn<undefined, [string, Listener]>(),
      setWindowOpenHandler: jest.fn<undefined, [() => unknown]>(),
      isDestroyed: () => false,
      send: jest.fn<undefined, [string, unknown]>(),
    },
    showOpenDialog: jest.fn<Promise<OpenResult>, unknown[]>(() =>
      Promise.resolve({ canceled: false, filePaths: ["a.qif"] }),
    ),
    showSaveDialog: jest.fn<Promise<SaveResult>, unknown[]>(() =>
      Promise.resolve({ canceled: false, filePath: "out.qif" }),
    ),
    ipcMain: new FakeIpcMain(),
    spawn: jest.fn<FakeChildProcess, unknown[]>(() => {
      const child = new FakeChildProcess();
      children.push(child);
      return child;
    }),
    children,
    sessions: [],
    retailerWindows: [],
    isPackaged: false,
    window: undefined,
    resolveReady,
    ready,
  };
}

/** The mocked `electron` module; every member reads the current fakes. */
function mockElectronModule(): unknown {
  // The main window is the one with a preload script; every other window is a retailer
  // window and is recorded separately with its own fake contents.
  class FakeBrowserWindow {
    readonly webContents: EntryFakes["webContents"] | MockRetailerContents;
    readonly hide = jest.fn<undefined, []>();
    readonly show = jest.fn<undefined, []>();
    private readonly windowListeners = new Map<string, Listener>();

    constructor(options: BrowserWindowConstructorOptions) {
      if (options.webPreferences?.preload === undefined) {
        const contents = new MockRetailerContents();
        this.webContents = contents;
        mockFakes.retailerWindows.push({
          options,
          contents,
          windowListeners: this.windowListeners,
          hide: this.hide,
        });
        return;
      }
      this.webContents = mockFakes.webContents;
      mockFakes.windowOptions.push(options);
      mockFakes.window = this;
    }

    isVisible(): boolean {
      return false;
    }

    on(event: string, listener: Listener): this {
      this.windowListeners.set(event, listener);
      return this;
    }

    loadFile(filePath: string): Promise<void> {
      return mockFakes.loadFile(filePath);
    }
  }
  return {
    session: {
      fromPartition: (partition: string): FakeSession => {
        const created: FakeSession = {
          partition,
          setPermissionRequestHandler: jest.fn<
            undefined,
            [PermissionRequestHandler]
          >(),
          setPermissionCheckHandler: jest.fn<
            undefined,
            [PermissionCheckHandler]
          >(),
        };
        mockFakes.sessions.push(created);
        return created;
      },
    },
    app: {
      getAppPath: () => "/app",
      getPath: (name: string) => path.join("/user-data", name),
      get isPackaged() {
        return mockFakes.isPackaged;
      },
      on: (event: string, listener: Listener) => {
        mockFakes.appListeners.set(event, listener);
      },
      whenReady: () => mockFakes.ready,
      quit: () => {
        mockFakes.quit();
      },
    },
    BrowserWindow: FakeBrowserWindow,
    dialog: {
      showOpenDialog: (...args: unknown[]) => mockFakes.showOpenDialog(...args),
      showSaveDialog: (...args: unknown[]) => mockFakes.showSaveDialog(...args),
    },
    ipcMain: {
      handle: (...args: Parameters<FakeIpcMain["handle"]>) => {
        mockFakes.ipcMain.handle(...args);
      },
    },
  };
}

jest.mock("electron", () => mockElectronModule());
jest.mock("node:child_process", () => ({
  spawn: (...args: unknown[]) => mockFakes.spawn(...args),
}));

const indexPath = path.join("/app", "dist", "renderer", "index.html");
const indexUrl = pathToFileURL(indexPath).href;

/** Load the entry in an isolated module registry, optionally past `whenReady`. */
async function loadEntry(options: { ready: boolean }): Promise<void> {
  await jest.isolateModulesAsync(async () => {
    await import("../../../desktop/main/index");
  });
  if (options.ready) {
    mockFakes.resolveReady();
  }
  await flushPromises();
}

/** Emit an `app` event with a fake event object and return its preventDefault mock. */
function emitBeforeQuit(): jest.Mock {
  const preventDefault = jest.fn();
  mockFakes.appListeners.get("before-quit")?.({ preventDefault });
  return preventDefault;
}

/** The listener registered with `webContents.on(event, ...)`. */
function webContentsListener(event: string): Listener {
  const call = mockFakes.webContents.on.mock.calls.find(
    ([name]) => name === event,
  );
  if (call === undefined) {
    throw new Error(`No ${event} listener was registered.`);
  }
  return call[1];
}

describe("desktop main entry", () => {
  beforeEach(() => {
    jest.useFakeTimers();
    mockFakes = createFakes();
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.resetAllMocks();
    jest.restoreAllMocks();
    Reflect.deleteProperty(process, "resourcesPath");
  });

  it("packaged mode spawns the resolved sidecar hidden", async () => {
    // Arrange
    const resources = "C:\\Program Files\\Quicken Helper\\resources";
    const logs = path.join("/user-data", "logs");
    mockFakes.isPackaged = true;
    Object.defineProperty(process, "resourcesPath", {
      value: resources,
      configurable: true,
      writable: true,
    });
    jest.replaceProperty(process, "env", { PATH: "C:\\Windows" });

    // Act
    await loadEntry({ ready: true });
    const call = mockFakes.spawn.mock.calls.at(0);

    // Assert
    expect(mockFakes.spawn).toHaveBeenCalledTimes(1);
    expect(call?.[0]).toBe(
      "C:\\Program Files\\Quicken Helper\\resources\\sidecar\\quicken-helper-sidecar.exe",
    );
    expect(call?.[1]).toEqual([]);
    expect(call?.[2]).toEqual({
      cwd: resources,
      windowsHide: true,
      shell: false,
      env: { PATH: "C:\\Windows", QUICKEN_HELPER_LOG_DIR: logs },
    });
  });

  it("creates the window with buildWindowOptions", async () => {
    // Arrange
    const expectedPreload = path.join(
      __dirname,
      "../../../desktop/main",
      "preload.cjs",
    );

    // Act
    await loadEntry({ ready: true });

    // Assert
    expect(mockFakes.windowOptions).toEqual([
      buildWindowOptions(expectedPreload),
    ]);
  });

  it("loads index.html with loadFile", async () => {
    // Arrange
    const expected = indexPath;

    // Act
    await loadEntry({ ready: true });

    // Assert
    expect(mockFakes.loadFile).toHaveBeenCalledWith(expected);
  });

  it("denies navigation", async () => {
    // Arrange
    await loadEntry({ ready: true });
    const guard = webContentsListener("will-navigate");
    const away = { preventDefault: jest.fn() };
    const home = { preventDefault: jest.fn() };

    // Act
    guard(away, "https://example.invalid/");
    guard(home, indexUrl);

    // Assert
    expect(away.preventDefault).toHaveBeenCalledTimes(1);
    expect(home.preventDefault).not.toHaveBeenCalled();
  });

  it("denies window open", async () => {
    // Arrange
    await loadEntry({ ready: true });
    const handler =
      mockFakes.webContents.setWindowOpenHandler.mock.calls.at(0)?.[0];

    // Act
    const result = handler?.();

    // Assert
    expect(result).toEqual({ action: "deny" });
  });

  it("registers IPC handlers and starts the lifecycle", async () => {
    // Arrange
    const expectedChannels = [
      CHANNEL_INVOKE,
      CHANNEL_GET_STATUS,
      CHANNEL_OPEN_FILE,
      CHANNEL_SAVE_FILE,
      CHANNEL_RETAILER_SYNC,
    ].sort();

    // Act
    await loadEntry({ ready: true });
    const child = mockFakes.children.at(0);
    child?.sendMessage({
      jsonrpc: "2.0",
      method: "task.progress",
      params: { task_id: "t", fraction: 0.5 },
    });
    await flushPromises();

    // Assert
    expect([...mockFakes.ipcMain.channels].sort()).toEqual(expectedChannels);
    expect(mockFakes.spawn).toHaveBeenCalledTimes(1);
    expect(mockFakes.spawn.mock.calls.at(0)?.[1]).toEqual([
      "-m",
      "quicken_helper.sidecar",
    ]);
    expect(mockFakes.spawn.mock.calls.at(0)?.[2]).toMatchObject({
      cwd: "/app",
      windowsHide: true,
      shell: false,
    });
    expect(child?.methods).toContain("system.handshake");
    expect(mockFakes.webContents.send).toHaveBeenCalledWith(CHANNEL_STATUS, {
      state: "handshaking",
      attempt: 1,
    });
    expect(mockFakes.webContents.send).toHaveBeenCalledWith(
      CHANNEL_NOTIFICATION,
      { method: "task.progress", params: { task_id: "t", fraction: 0.5 } },
    );
  });

  it("routes the file dialogs to the main window", async () => {
    // Arrange
    await loadEntry({ ready: true });
    const event = fakeEvent(mockFakes.webContents, indexUrl);

    // Act
    const opened = await mockFakes.ipcMain.invoke(CHANNEL_OPEN_FILE, event, {});
    const saved = await mockFakes.ipcMain.invoke(CHANNEL_SAVE_FILE, event, {});

    // Assert
    expect(opened).toEqual({ ok: true, result: ["a.qif"] });
    expect(saved).toEqual({ ok: true, result: "out.qif" });
    expect(mockFakes.showOpenDialog).toHaveBeenCalledWith(mockFakes.window, {
      properties: ["openFile"],
    });
    expect(mockFakes.showSaveDialog).toHaveBeenCalledWith(mockFakes.window, {});
  });

  it("before-quit prevents default once, awaits stop, then quits", async () => {
    // Arrange
    await loadEntry({ ready: true });
    const child = mockFakes.children.at(0);

    // Act
    const first = emitBeforeQuit();
    await flushPromises();
    const quitBeforeExit = mockFakes.quit.mock.calls.length;
    child?.exit(0);
    await flushPromises();
    const second = emitBeforeQuit();

    // Assert
    expect(first).toHaveBeenCalledTimes(1);
    expect(child?.methods).toContain("system.shutdown");
    expect(quitBeforeExit).toBe(0);
    expect(mockFakes.quit).toHaveBeenCalledTimes(1);
    expect(second).not.toHaveBeenCalled();
  });

  it("requests each retailer partition by its profile name", async () => {
    // Arrange
    const expected = ["persist:retailer-target", "persist:retailer-walmart"];

    // Act
    await loadEntry({ ready: true });

    // Assert
    expect(mockFakes.sessions.map((created) => created.partition)).toEqual(
      expected,
    );
  });

  it("creates retailer windows hidden with buildRetailerWindowOptions and no preload", async () => {
    // Arrange
    const expectedCount = 2;

    // Act
    await loadEntry({ ready: true });

    // Assert
    expect(mockFakes.retailerWindows).toHaveLength(expectedCount);
    expect(mockFakes.retailerWindows.map((record) => record.options)).toEqual(
      mockFakes.sessions.map((created) => buildRetailerWindowOptions(created)),
    );
    for (const record of mockFakes.retailerWindows) {
      expect(record.options.show).toBe(false);
      expect(record.options.webPreferences).not.toHaveProperty("preload");
    }
  });

  it("installs the deny permission handlers and the window-open denial on each retailer", async () => {
    // Arrange
    await loadEntry({ ready: true });

    // Act
    const openHandlers = mockFakes.retailerWindows.map(
      (record) => record.contents.setWindowOpenHandler.mock.calls.at(0)?.[0],
    );

    // Assert
    // The entry loads in an isolated module registry, so its handlers are compared with
    // the deny functions by name and by their answers.
    expect(mockFakes.sessions).toHaveLength(2);
    for (const created of mockFakes.sessions) {
      const request = created.setPermissionRequestHandler.mock.calls.at(0)?.[0];
      const check = created.setPermissionCheckHandler.mock.calls.at(0)?.[0];
      const callback = jest.fn<undefined, [boolean]>();
      request?.(undefined, "media", callback);
      expect(request?.name).toBe(denyPermissionRequest.name);
      expect(check?.name).toBe(denyPermissionCheck.name);
      expect(callback.mock.calls).toEqual([[false]]);
      expect(check?.(undefined, "geolocation")).toBe(false);
    }
    expect(openHandlers.map((handler) => handler?.())).toEqual([
      { action: "deny" },
      { action: "deny" },
    ]);
  });

  it("blocks a retailer navigation outside the allowlist on navigate and redirect", async () => {
    // Arrange: a running sync, so the blocked navigation ends it with an error status.
    await loadEntry({ ready: true });
    const contents = mockFakes.retailerWindows.at(0)?.contents;
    const navigate = { preventDefault: jest.fn() };
    const redirect = { preventDefault: jest.fn() };
    await mockFakes.ipcMain.invoke(
      CHANNEL_RETAILER_SYNC,
      fakeEvent(mockFakes.webContents, indexUrl),
      { action: "start", retailer: "target" },
    );
    await flushPromises();

    // Act
    contents?.fire("will-navigate", navigate, "https://blocked.invalid/");
    contents?.fire("will-redirect", redirect, "http://blocked.invalid/");

    // Assert
    expect(navigate.preventDefault).toHaveBeenCalledTimes(1);
    expect(redirect.preventDefault).toHaveBeenCalledTimes(1);
    expect(mockFakes.webContents.send).toHaveBeenCalledWith(
      CHANNEL_RETAILER_SYNC_STATUS,
      { retailer: "target", state: "error", reason: "navigation_blocked" },
    );
  });

  it("reports a stopped page load of a retailer window to its controller", async () => {
    // Arrange: a running sync whose start page finished loading with no capture.
    await loadEntry({ ready: true });
    const contents = mockFakes.retailerWindows.at(1)?.contents;
    await mockFakes.ipcMain.invoke(
      CHANNEL_RETAILER_SYNC,
      fakeEvent(mockFakes.webContents, indexUrl),
      { action: "start", retailer: "walmart" },
    );
    await flushPromises();
    const sendsBefore = mockFakes.webContents.send.mock.calls.length;

    // Act
    contents?.fire("did-stop-loading");

    // Assert: the classified page changes the walmart status, which is sent again.
    expect(mockFakes.webContents.send.mock.calls.length).toBeGreaterThan(
      sendsBefore,
    );
    expect(mockFakes.webContents.send).toHaveBeenLastCalledWith(
      CHANNEL_RETAILER_SYNC_STATUS,
      expect.objectContaining({ retailer: "walmart" }),
    );
  });

  it("sends a retailer status to the main window when a sync starts", async () => {
    // Arrange
    await loadEntry({ ready: true });
    const event = fakeEvent(mockFakes.webContents, indexUrl);

    // Act
    const outcome = await mockFakes.ipcMain.invoke(
      CHANNEL_RETAILER_SYNC,
      event,
      { action: "start", retailer: "walmart" },
    );
    await flushPromises();

    // Assert
    expect(outcome).toMatchObject({
      ok: true,
      result: { retailer: "walmart", state: "syncing" },
    });
    expect(mockFakes.webContents.send).toHaveBeenCalledWith(
      CHANNEL_RETAILER_SYNC_STATUS,
      expect.objectContaining({ retailer: "walmart", state: "syncing" }),
    );
    expect(mockFakes.retailerWindows.at(1)?.contents.loadedUrls).toHaveLength(
      1,
    );
  });

  it("closing a retailer window hides it and cancels, except during the quit sequence", async () => {
    // Arrange
    await loadEntry({ ready: true });
    const record = mockFakes.retailerWindows.at(0);
    const close = record?.windowListeners.get("close");
    const userClose = { preventDefault: jest.fn() };
    const quitClose = { preventDefault: jest.fn() };

    // Act
    close?.(userClose);
    emitBeforeQuit();
    close?.(quitClose);

    // Assert
    expect(userClose.preventDefault).toHaveBeenCalledTimes(1);
    expect(record?.hide).toHaveBeenCalledTimes(1);
    expect(quitClose.preventDefault).not.toHaveBeenCalled();
  });

  it("starts a startup sync for a retailer with a recorded success once the sidecar is ready", async () => {
    // Arrange
    await loadEntry({ ready: true });
    const child = mockFakes.children.at(0);

    // Act
    child?.respond("system.handshake", handshakeResult());
    await flushPromises();
    child?.respond("orders.sync.status", {
      retailers: [
        { retailer: "target", last_success_at: "2026-01-15T10:00:00Z" },
        { retailer: "walmart", last_success_at: null },
      ],
    });
    await flushPromises();

    // Assert
    expect(child?.methods).toContain("orders.sync.status");
    expect(mockFakes.webContents.send).toHaveBeenCalledWith(
      CHANNEL_RETAILER_SYNC_STATUS,
      expect.objectContaining({
        retailer: "target",
        state: "syncing",
        origin: "startup",
      }),
    );
    expect(mockFakes.webContents.send).not.toHaveBeenCalledWith(
      CHANNEL_RETAILER_SYNC_STATUS,
      expect.objectContaining({ retailer: "walmart" }),
    );
  });

  it("does not hold a quit before the window is ready", async () => {
    // Arrange
    await loadEntry({ ready: false });

    // Act
    const preventDefault = emitBeforeQuit();

    // Assert
    expect(preventDefault).not.toHaveBeenCalled();
    expect(mockFakes.spawn).not.toHaveBeenCalled();
  });
});
