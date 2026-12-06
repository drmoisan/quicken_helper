/**
 * Electron main-process entry: thin wiring of the tested modules (decision 7). It builds
 * the window, the sidecar lifecycle, the IPC handlers, the notification forwarder, and the
 * hidden retailer windows with their sync controllers and start-up sync, and runs the quit
 * sequence of decision 17. Logic lives in the imported modules.
 */
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

import { app, BrowserWindow, dialog, ipcMain, session } from "electron";

import type { SyncRetailer } from "../shared/protocol/v1-methods";
import { createConsoleLogger } from "./console-logger";
import { createFileDialogs } from "./dialog-adapter";
import { registerIpcHandlers } from "./ipc-handlers";
import type { JsonRpcClient } from "./json-rpc-client";
import { createNotificationForwarder } from "./notification-forwarder";
import type { SidecarCommandResolution } from "./ports";
import { resolveInterpreter } from "./python-command";
import type { RetailerProfile } from "./retailers/retailer-profile";
import {
  buildRetailerWindowOptions,
  createRetailerNavigationGuard,
  denyPermissionCheck,
  denyPermissionRequest,
} from "./retailers/retailer-window-options";
import { createStartupSync } from "./retailers/startup-sync";
import {
  createSyncController,
  type SyncController,
} from "./retailers/sync-controller";
import { TARGET_PROFILE } from "./retailers/target-profile";
import { WALMART_PROFILE } from "./retailers/walmart-profile";
import { resolveSidecarCommand } from "./sidecar-command";
import {
  DEFAULT_LIFECYCLE_CONFIG,
  SidecarLifecycle,
} from "./sidecar-lifecycle";
import { systemClock } from "./system-clock";
import { systemTimers } from "./system-timers";
import {
  buildWindowOptions,
  createNavigationGuard,
  denyWindowOpen,
  isTrustedSender,
} from "./window-options";

const appRoot = app.getAppPath();
// The bundled main and preload scripts sit together in dist/desktop.
const preloadPath = path.join(__dirname, "preload.cjs");
const indexPath = path.join(appRoot, "dist", "renderer", "index.html");
const indexUrl = pathToFileURL(indexPath).href;
const logger = createConsoleLogger({ clock: systemClock });
let lifecycle: SidecarLifecycle | undefined;
let quitting = false;
// Environment of the last resolved sidecar command; the spawner passes it to the child.
let sidecarEnv: Record<string, string> = {};

/**
 * Resolve the sidecar command for this launch (spec DPK-8, DPK-9): the frozen sidecar
 * under the resources folder when packaged, otherwise the development interpreter. The
 * child runs hidden, from the resources folder when packaged (the application path is
 * an archive there) and from the application root in development.
 */
function resolveLaunchCommand(): SidecarCommandResolution {
  const resolved = resolveSidecarCommand({
    isPackaged: app.isPackaged,
    resourcesPath: process.resourcesPath,
    logDirectory: app.getPath("logs"),
    env: process.env,
    defaultPython: resolveInterpreter({
      env: process.env,
      platform: process.platform,
      appRoot,
      isPackaged: app.isPackaged,
      fileExists: existsSync,
    }),
  });
  sidecarEnv = resolved.env;
  return {
    ok: true,
    command: resolved.command,
    args: resolved.args,
    options: {
      cwd: app.isPackaged ? process.resourcesPath : appRoot,
      windowsHide: true,
      shell: false,
    },
  };
}

/**
 * Create the hidden window of one retailer in its own session partition, apply the
 * security settings of spec rules S1 to S4, and create its sync controller (rule S7: the
 * Electron values are created here and passed to the controller as ports).
 */
function createRetailerSync(
  profile: RetailerProfile,
  client: JsonRpcClient,
  publish: (status: SyncController["status"]) => void,
): SyncController {
  const retailerSession = session.fromPartition(profile.partition);
  retailerSession.setPermissionRequestHandler(denyPermissionRequest);
  retailerSession.setPermissionCheckHandler(denyPermissionCheck);
  const retailerWindow = new BrowserWindow(
    buildRetailerWindowOptions(retailerSession),
  );
  const contents = retailerWindow.webContents;
  contents.setWindowOpenHandler(denyWindowOpen);
  const controller = createSyncController({
    profile,
    window: retailerWindow,
    sender: client,
    onNotification: client.onNotification.bind(client),
    timers: systemTimers,
    clock: systemClock,
    logger,
    publish,
    // The fill reads `orders.sync.login_secret` and inserts nothing when the opt-in is
    // off or no login is stored, so the fill is offered on every login page.
    isFillOffered: () => true,
  });
  const guard = createRetailerNavigationGuard(profile, () => {
    controller.dispatch({ type: "navigation_blocked" });
  });
  contents.on("will-navigate", guard);
  contents.on("will-redirect", guard);
  contents.on("did-stop-loading", () => {
    controller.pageStoppedLoading();
  });
  // Closing the window by the user hides it and reports `window_closed`, so the session
  // and the controller stay usable; during the quit sequence the window closes.
  retailerWindow.on("close", (event) => {
    if (quitting) {
      return;
    }
    event.preventDefault();
    retailerWindow.hide();
    controller.dispatch({ type: "window_closed" });
  });
  return controller;
}

/** Create the main window and start the sidecar once Electron is ready. */
function onReady(): void {
  const window = new BrowserWindow(buildWindowOptions(preloadPath));
  const webContents = window.webContents;
  webContents.on("will-navigate", createNavigationGuard(indexUrl));
  webContents.setWindowOpenHandler(denyWindowOpen);
  const forwarder = createNotificationForwarder(webContents);
  const sidecar = new SidecarLifecycle({
    resolveCommand: resolveLaunchCommand,
    spawn: (command, args, options) =>
      spawn(command, [...args], { ...options, env: sidecarEnv }),
    timers: systemTimers,
    logger,
    // Statuses arrive only after `sidecar.start()` below, when `startup` exists.
    onStatus: (status) => {
      forwarder.forwardStatus(status);
      startup.onSidecarStatus(status);
    },
  });
  lifecycle = sidecar;
  sidecar.client.onNotification(forwarder.forwardNotification);
  const createFor = (profile: RetailerProfile): SyncController =>
    createRetailerSync(
      profile,
      sidecar.client,
      forwarder.forwardRetailerSyncStatus,
    );
  const retailerControllers: Readonly<Record<SyncRetailer, SyncController>> = {
    target: createFor(TARGET_PROFILE),
    walmart: createFor(WALMART_PROFILE),
  };
  const startup = createStartupSync({
    requestStatus: () =>
      sidecar.client.request(
        "orders.sync.status",
        {},
        { timeoutMs: DEFAULT_LIFECYCLE_CONFIG.requestTimeoutMs },
      ),
    dispatch: (retailer, event) => {
      const { [retailer]: controller } = retailerControllers;
      controller.dispatch(event);
    },
  });
  registerIpcHandlers({
    ipcMain,
    isTrustedSender: (event) =>
      isTrustedSender(event, { webContents, indexUrl }),
    client: sidecar.client,
    lifecycle: sidecar,
    dialogs: createFileDialogs({
      showOpenDialog: (request) => dialog.showOpenDialog(window, request),
      showSaveDialog: (request) => dialog.showSaveDialog(window, request),
    }),
    retailerControllers,
  });
  void window.loadFile(indexPath);
  sidecar.start();
}

// Decision 17: hold the first quit until the sidecar has stopped, then quit again.
app.on("before-quit", (event) => {
  if (quitting || lifecycle === undefined) {
    return;
  }
  quitting = true;
  event.preventDefault();
  void lifecycle.stop().then(() => {
    app.quit();
    return undefined;
  });
});

void app.whenReady().then(() => {
  onReady();
  return undefined;
});
