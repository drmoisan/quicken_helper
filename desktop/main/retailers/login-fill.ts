/**
 * The optional stored-login fill (spec `### Stored login`, decision D3, rule S9). The fill
 * runs only in a visible `login_required` window on an allowlisted `https:` login page with
 * a single visible password input. Constant isolated-world scripts locate and focus the
 * fields; the stored values reach the page only through `webContents.insertText`. No
 * click, key, or submit input is sent, and no value is placed in script source or a log.
 */
import { isJsonObject } from "../../shared/protocol/json-rpc";
import type { SyncRetailer } from "../../shared/protocol/v1-methods";
import type { SyncState } from "../../shared/retailer-sync/sync-state";
import type { RequestSender } from "../json-rpc-client";
import type { Logger, RetailerWindowLike } from "../ports";
import { parseUrl, type RetailerProfile } from "./retailer-profile";

/** The isolated world of the fill scripts, separate from the page's own scripts. */
export const LOGIN_FILL_WORLD_ID = 1069;

/**
 * Count the visible password inputs of the main document and, when exactly one is present,
 * focus the single visible user-name input if there is one. The script holds no value and
 * returns counts and booleans only.
 */
export const LOCATOR_SCRIPT = `(() => {
  const visible = (element) => element.getClientRects().length > 0;
  const passwords = Array.from(document.querySelectorAll('input[type="password"]')).filter(visible);
  const names = Array.from(document.querySelectorAll('input[autocomplete="username"], input[type="email"]')).filter(visible);
  let usernameFocused = false;
  if (passwords.length === 1 && names.length === 1) {
    names[0].focus();
    usernameFocused = document.activeElement === names[0];
  }
  return { passwordInputs: passwords.length, usernameFocused };
})()`;

/** Focus the single visible password input; returns a boolean only. */
export const PASSWORD_FOCUS_SCRIPT = `(() => {
  const passwords = Array.from(document.querySelectorAll('input[type="password"]')).filter((element) => element.getClientRects().length > 0);
  if (passwords.length !== 1) {
    return { focused: false };
  }
  passwords[0].focus();
  return { focused: document.activeElement === passwords[0] };
})()`;

/** Collaborators of one fill attempt. */
export interface LoginFillDeps {
  readonly retailer: SyncRetailer;
  readonly profile: RetailerProfile;
  readonly window: RetailerWindowLike;
  readonly sender: RequestSender;
  /** The retailer's current sync state, read again after each asynchronous step. */
  readonly getState: () => SyncState;
  readonly logger: Logger;
}

/** Why a fill attempt ended; logged as a code. */
export type LoginFillOutcome =
  | "filled"
  | "precondition_failed"
  | "not_enabled"
  | "no_single_password_input"
  | "focus_failed";

/** The timeout of the `orders.sync.login_secret` request. */
const SECRET_TIMEOUT_MS = 10_000;

/** Return true when the state, window, and page still allow a fill. */
function preconditionsHold(deps: LoginFillDeps): boolean {
  const webContents = deps.window.webContents;
  const url = parseUrl(webContents.getURL());
  return (
    deps.getState().state === "login_required" &&
    deps.window.isVisible() &&
    url !== null &&
    url.protocol === "https:" &&
    deps.profile.hosts.includes(url.hostname) &&
    deps.profile.loginPathPatterns.some((pattern) => pattern.test(url.pathname))
  );
}

/** Read one field of a script or protocol result. */
function field(value: unknown, key: string): unknown {
  return isJsonObject(value)
    ? new Map(Object.entries(value)).get(key)
    : undefined;
}

/** Read the stored login from a `login_secret` result; undefined when not enabled. */
function readSecret(
  result: unknown,
): { username: string; password: string } | undefined {
  const username = field(result, "username");
  const password = field(result, "password");
  return field(result, "enabled") === true &&
    typeof username === "string" &&
    typeof password === "string"
    ? { username, password }
    : undefined;
}

/** Run one constant script in the fill world. */
function runScript(deps: LoginFillDeps, code: string): Promise<unknown> {
  return deps.window.webContents.executeJavaScriptInIsolatedWorld(
    LOGIN_FILL_WORLD_ID,
    [{ code }],
  );
}

/** Steps of the fill after the secret arrived; the secret stays in this call only. */
async function fillFields(
  deps: LoginFillDeps,
  username: string,
  password: string,
): Promise<LoginFillOutcome> {
  const located = await runScript(deps, LOCATOR_SCRIPT);
  if (field(located, "passwordInputs") !== 1) {
    return "no_single_password_input";
  }
  // The user name is inserted only when the locator focused a single user-name input;
  // every insert re-checks the preconditions, because the page may have changed.
  if (field(located, "usernameFocused") === true) {
    if (!preconditionsHold(deps)) {
      return "precondition_failed";
    }
    await deps.window.webContents.insertText(username);
  }
  const focusedPassword = await runScript(deps, PASSWORD_FOCUS_SCRIPT);
  if (field(focusedPassword, "focused") !== true) {
    return "focus_failed";
  }
  if (!preconditionsHold(deps)) {
    return "precondition_failed";
  }
  await deps.window.webContents.insertText(password);
  return "filled";
}

/**
 * Attempt the stored-login fill once.
 *
 * @param deps The retailer, window, sender, state reader, and logger.
 * @returns The outcome code, which is also logged with the retailer identifier only.
 */
export async function runLoginFill(
  deps: LoginFillDeps,
): Promise<LoginFillOutcome> {
  const outcome = await attemptFill(deps);
  deps.logger.info("Retailer login fill finished.", {
    retailer: deps.retailer,
    outcome,
  });
  return outcome;
}

/** The fill steps without logging. */
async function attemptFill(deps: LoginFillDeps): Promise<LoginFillOutcome> {
  if (!preconditionsHold(deps)) {
    return "precondition_failed";
  }
  const reply = await deps.sender.request(
    "orders.sync.login_secret",
    { retailer: deps.retailer },
    { timeoutMs: SECRET_TIMEOUT_MS },
  );
  const storedLogin = reply.ok ? readSecret(reply.result) : undefined;
  if (storedLogin === undefined) {
    return "not_enabled";
  }
  // The state can change while the reply is in flight; a late secret is discarded.
  if (!preconditionsHold(deps)) {
    return "precondition_failed";
  }
  return fillFields(deps, storedLogin.username, storedLogin.password);
}
