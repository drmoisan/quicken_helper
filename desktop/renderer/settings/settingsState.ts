import type { InvokeError } from "../../shared/ipc/bridge-api";
import { isJsonObject } from "../../shared/protocol/json-rpc";
import {
  ErrorCode,
  type DefinitionReloadResult,
  type DefinitionStatusResult,
  type DefinitionVersion,
  type FamilyProfileDocument,
  type ProfileGetResult,
  type ValidationResultDocument,
} from "../../shared/protocol/v1-methods";

/** The message shown when a reload is rejected. */
export const RELOAD_REJECTED_MESSAGE =
  "The edited definition was rejected; the previous definition stays active.";

/** The message shown when a reload is accepted. */
export const RELOAD_ACCEPTED_MESSAGE = "The definition was reloaded.";

/** The message shown for -32007. */
export const BUSY_MESSAGE =
  "The sidecar is busy with another task. Try again when it finishes.";

/** The message shown for -32003. */
export const IO_ERROR_MESSAGE =
  "The settings files could not be read or written.";

/** The message shown after a successful profile save. */
export const PROFILE_SAVED_MESSAGE = "The family profile was saved.";

/** The message shown for -32002 with `data.required` `storage`. */
export const STORAGE_UNAVAILABLE_MESSAGE =
  "Storage is not ready. The category definition and its versions are unavailable; the family profile can still be edited.";

/** The state of the settings view. */
export interface SettingsState {
  /** `loading` until the mount calls finish; `error` when they failed. */
  readonly phase: "loading" | "loaded" | "error";
  /** True while a reload or save is in flight. */
  readonly busy: boolean;
  readonly status: DefinitionStatusResult | null;
  readonly versions: readonly DefinitionVersion[];
  readonly profile: FamilyProfileDocument | null;
  readonly profileValidation: ValidationResultDocument | null;
  /** The outcome message of the last reload, or null. */
  readonly reloadMessage: string | null;
  /** The message of the last failed call or the last save, or null. */
  readonly message: string | null;
}

/** An event that changes the settings state. */
export type SettingsAction =
  | {
      readonly type: "loaded";
      readonly status: DefinitionStatusResult;
      readonly versions: readonly DefinitionVersion[];
      readonly profile: ProfileGetResult;
    }
  | { readonly type: "started" }
  | { readonly type: "reloaded"; readonly result: DefinitionReloadResult }
  | {
      readonly type: "versionsLoaded";
      readonly versions: readonly DefinitionVersion[];
    }
  | { readonly type: "profileSaved"; readonly profile: FamilyProfileDocument }
  | {
      readonly type: "definitionUnavailable";
      readonly profile: ProfileGetResult;
      readonly error: InvokeError;
    }
  | { readonly type: "failed"; readonly error: InvokeError };

/** The state before the mount calls finish. */
export const INITIAL_SETTINGS_STATE: SettingsState = {
  phase: "loading",
  busy: false,
  status: null,
  versions: [],
  profile: null,
  profileValidation: null,
  reloadMessage: null,
  message: null,
};

/**
 * Return true when `error` is -32002 `invalid_state` requiring storage, which the
 * sidecar answers for the definition and version methods while storage is not ready.
 *
 * @param error The error of a failed call.
 * @returns Whether the error reports that storage is not ready.
 */
export function isStorageUnavailable(error: InvokeError): boolean {
  const data = error.data;
  return (
    error.code === ErrorCode.invalidState &&
    isJsonObject(data) &&
    data.required === "storage"
  );
}

/**
 * Return the text of a failed settings call: the storage message, the busy message,
 * the I/O message, the failing path of -32602, or the code and message of any other
 * error.
 *
 * @param error The error of the failed call.
 * @returns The text to show.
 */
export function describeSettingsError(error: InvokeError): string {
  if (isStorageUnavailable(error)) {
    return STORAGE_UNAVAILABLE_MESSAGE;
  }
  if (error.code === ErrorCode.busy) {
    return BUSY_MESSAGE;
  }
  if (error.code === ErrorCode.ioError) {
    return IO_ERROR_MESSAGE;
  }
  if (error.code === ErrorCode.invalidParams) {
    const data = error.data;
    // The sidecar names the first failing profile path in data.param.
    return isJsonObject(data) && typeof data.param === "string"
      ? `Invalid value at ${data.param}: ${String(data.reason)}`
      : `Invalid value: ${error.message}`;
  }
  return `Request failed (code ${String(error.code)}): ${error.message}`;
}

/**
 * Return the state after `action`.
 *
 * @param state The current state.
 * @param action The event.
 * @returns The next state.
 */
export function settingsReducer(
  state: SettingsState,
  action: SettingsAction,
): SettingsState {
  switch (action.type) {
    case "loaded":
      return {
        ...state,
        phase: "loaded",
        status: action.status,
        versions: action.versions,
        profile: action.profile.profile,
        profileValidation: action.profile.validation,
      };
    case "started":
      return { ...state, busy: true, message: null };
    case "reloaded": {
      const { accepted, active, validation } = action.result;
      return {
        ...state,
        busy: false,
        status:
          state.status === null
            ? null
            : { ...state.status, active, last_validation: validation },
        reloadMessage: accepted
          ? RELOAD_ACCEPTED_MESSAGE
          : RELOAD_REJECTED_MESSAGE,
      };
    }
    case "versionsLoaded":
      return { ...state, versions: action.versions };
    case "profileSaved":
      return {
        ...state,
        busy: false,
        profile: action.profile,
        profileValidation: { valid: true, issues: [] },
        message: PROFILE_SAVED_MESSAGE,
      };
    case "definitionUnavailable":
      // The profile loaded while the definition and versions need storage.
      return {
        ...state,
        phase: "loaded",
        status: null,
        versions: [],
        profile: action.profile.profile,
        profileValidation: action.profile.validation,
        message: describeSettingsError(action.error),
      };
    case "failed":
      return {
        ...state,
        busy: false,
        phase: state.phase === "loading" ? "error" : state.phase,
        message: describeSettingsError(action.error),
      };
  }
}
