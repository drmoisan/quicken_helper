/**
 * Electron main-process entry: thin wiring of the tested modules (decision 7). It builds
 * the window, the sidecar lifecycle, the IPC handlers, and the notification forwarder, and
 * runs the quit sequence of decision 17. Logic lives in the imported modules.
 */
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

import { app, BrowserWindow, dialog, ipcMain } from "electron";

import { createConsoleLogger } from "./console-logger";
import { createFileDialogs } from "./dialog-adapter";
import { registerIpcHandlers } from "./ipc-handlers";
import { createNotificationForwarder } from "./notification-forwarder";
import type { SidecarCommandResolution } from "./ports";
import { resolveInterpreter } from "./python-command";
import { resolveSidecarCommand } from "./sidecar-command";
import { SidecarLifecycle } from "./sidecar-lifecycle";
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
    onStatus: forwarder.forwardStatus,
  });
  lifecycle = sidecar;
  sidecar.client.onNotification(forwarder.forwardNotification);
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
