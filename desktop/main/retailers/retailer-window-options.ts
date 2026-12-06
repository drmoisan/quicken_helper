/**
 * Security settings of the hidden retailer windows (spec `## Electron Security`, rules S1
 * to S4). Every function is pure; `desktop/main/index.ts` applies them to the Electron
 * values it creates.
 */
import { denyWindowOpen } from "../window-options";
import {
  isAllowlistedHttpsUrl,
  type RetailerProfile,
} from "./retailer-profile";

/** The constructor options of a retailer `BrowserWindow` (S1). */
export interface RetailerWindowOptions<Session> {
  readonly show: false;
  readonly webPreferences: {
    readonly contextIsolation: true;
    readonly nodeIntegration: false;
    readonly sandbox: true;
    readonly webSecurity: true;
    readonly devTools: false;
    readonly session: Session;
  };
}

/**
 * Build the options of a hidden retailer window: no preload script, isolation and sandbox
 * on, DevTools off (risk K5), and the retailer's own session partition.
 *
 * @param session The session of the retailer partition.
 * @returns The BrowserWindow constructor options.
 */
export function buildRetailerWindowOptions<Session>(
  session: Session,
): RetailerWindowOptions<Session> {
  return {
    show: false,
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      webSecurity: true,
      devTools: false,
      session,
    },
  };
}

/**
 * Permission request handler of a retailer session: deny every permission (S2).
 *
 * @param _webContents The requesting contents (unused).
 * @param _permission The requested permission (unused).
 * @param callback Receives false.
 */
export function denyPermissionRequest(
  _webContents: unknown,
  _permission: string,
  callback: (granted: boolean) => void,
): void {
  callback(false);
}

/**
 * Permission check handler of a retailer session: deny every permission (S2).
 *
 * @returns Always false.
 */
export function denyPermissionCheck(): boolean {
  return false;
}

/**
 * `setWindowOpenHandler` of a retailer window: deny every new window (S3).
 *
 * @returns The deny action of the main window's handler.
 */
export function denyRetailerWindowOpen(): { action: "deny" } {
  return denyWindowOpen();
}

/**
 * Return true only for an `https:` URL whose host, parsed with the WHATWG URL class, is
 * in the profile allowlist (S4).
 *
 * @param url The navigation target.
 * @param profile The retailer profile.
 * @returns Whether the navigation is allowed.
 */
export function isAllowedRetailerNavigation(
  url: string,
  profile: RetailerProfile,
): boolean {
  return isAllowlistedHttpsUrl(url, profile);
}

/**
 * Create the `will-navigate` and `will-redirect` listener of a retailer window: a
 * navigation outside the allowlist is cancelled and reported without its URL.
 *
 * @param profile The retailer profile.
 * @param onBlocked Called once per cancelled navigation.
 * @returns The listener.
 */
export function createRetailerNavigationGuard(
  profile: RetailerProfile,
  onBlocked: () => void,
): (event: { preventDefault(): void }, url: string) => void {
  return (event, url) => {
    if (!isAllowedRetailerNavigation(url, profile)) {
      event.preventDefault();
      onBlocked();
    }
  };
}
