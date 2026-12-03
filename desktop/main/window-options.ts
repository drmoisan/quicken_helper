import type { BrowserWindowConstructorOptions } from "electron";

import type { IpcInvokeEventLike } from "./ports";

/** The Content Security Policy of the renderer (spec decision 3). */
const CONTENT_SECURITY_POLICY_DIRECTIVES: readonly string[] = [
  "default-src 'self'",
  "script-src 'self'",
  "style-src 'self'",
  "img-src 'self' data:",
  "connect-src 'self'",
  "object-src 'none'",
  "base-uri 'none'",
  "form-action 'none'",
  "frame-ancestors 'none'",
];

/**
 * Return the renderer Content Security Policy; `desktop/renderer/index.html` carries the
 * same string in its CSP meta tag, because `loadFile` pages receive no response headers.
 *
 * @returns The policy string.
 */
export function buildContentSecurityPolicy(): string {
  return CONTENT_SECURITY_POLICY_DIRECTIVES.join("; ");
}

/**
 * Build the main window options with the D7 security settings.
 *
 * @param preloadPath The absolute path of the bundled preload script.
 * @returns The BrowserWindow constructor options.
 */
export function buildWindowOptions(
  preloadPath: string,
): BrowserWindowConstructorOptions {
  return {
    width: 1200,
    height: 800,
    title: "Quicken Helper",
    webPreferences: {
      preload: preloadPath,
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      webSecurity: true,
    },
  };
}

/** The window and page an IPC message must come from to be trusted. */
export interface TrustedOrigin {
  /** The main window `webContents`. */
  readonly webContents: unknown;
  /** The file URL of the loaded `index.html`. */
  readonly indexUrl: string;
}

/**
 * Return true only for a message from the main window whose frame shows `index.html`.
 *
 * @param event The IPC event.
 * @param origin The main window `webContents` and the `index.html` file URL.
 * @returns Whether the sender is trusted (spec decision 6).
 */
export function isTrustedSender(
  event: IpcInvokeEventLike,
  origin: TrustedOrigin,
): boolean {
  return (
    event.sender === origin.webContents &&
    event.senderFrame?.url === origin.indexUrl
  );
}

/**
 * Return true only for navigation to the loaded `index.html` file URL.
 *
 * @param url The navigation target.
 * @param indexUrl The file URL of the loaded `index.html`.
 * @returns Whether the navigation is allowed.
 */
export function isAllowedNavigation(url: string, indexUrl: string): boolean {
  return url === indexUrl;
}

/**
 * Create a `will-navigate` listener that cancels every navigation away from `index.html`.
 *
 * @param indexUrl The file URL of the loaded `index.html`.
 * @returns The listener for `webContents.on("will-navigate", ...)`.
 */
export function createNavigationGuard(
  indexUrl: string,
): (event: { preventDefault(): void }, url: string) => void {
  return (event, url) => {
    if (!isAllowedNavigation(url, indexUrl)) {
      event.preventDefault();
    }
  };
}

/** The `setWindowOpenHandler` result that denies every new window. */
export function denyWindowOpen(): { action: "deny" } {
  return { action: "deny" };
}
