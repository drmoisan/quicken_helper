/**
 * Electron preload entry: thin wiring that exposes the bridge as `window.quickenHelper`
 * (decision 7). The bridge logic lives in create-bridge.ts.
 */
import { contextBridge, ipcRenderer } from "electron";

import { createBridge } from "./create-bridge";

contextBridge.exposeInMainWorld("quickenHelper", createBridge(ipcRenderer));
