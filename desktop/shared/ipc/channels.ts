import { METHOD_NAMES, type MethodName } from "../protocol/v1-methods";

/** Renderer to main: call a sidecar method (`invoke`/`handle`). */
export const CHANNEL_INVOKE = "quicken-helper:invoke";
/** Renderer to main: read the current sidecar status. */
export const CHANNEL_GET_STATUS = "quicken-helper:get-status";
/** Renderer to main: show an open-file dialog. */
export const CHANNEL_OPEN_FILE = "quicken-helper:open-file";
/** Renderer to main: show a save-file dialog. */
export const CHANNEL_SAVE_FILE = "quicken-helper:save-file";
/** Main to renderer: a protocol notification (`webContents.send`). */
export const CHANNEL_NOTIFICATION = "quicken-helper:notification";
/** Main to renderer: a sidecar status change. */
export const CHANNEL_STATUS = "quicken-helper:status";

/** A method the main process owns; the renderer may not call it. */
export type SystemMethod = Extract<MethodName, `system.${string}`>;

/** A method the renderer may call through `window.quickenHelper.invoke`. */
export type RendererMethod = Exclude<MethodName, SystemMethod>;

/**
 * Return true when `name` is a method name the renderer may call.
 *
 * @param name The method name to test.
 * @returns Whether the method is not a `system.` method.
 */
function isRendererMethodName(name: MethodName): name is RendererMethod {
  return !name.startsWith("system.");
}

/** Every v1 method except the `system.` methods, which the main process owns. */
export const RENDERER_METHOD_ALLOWLIST: readonly RendererMethod[] =
  METHOD_NAMES.filter(isRendererMethodName);

const allowedMethods: ReadonlySet<string> = new Set(RENDERER_METHOD_ALLOWLIST);

/**
 * Return true when `name` is on the renderer method allowlist.
 *
 * @param name The method name the renderer asked for.
 * @returns Whether the renderer may call the method.
 */
export function isAllowedMethod(name: unknown): name is RendererMethod {
  return typeof name === "string" && allowedMethods.has(name);
}
