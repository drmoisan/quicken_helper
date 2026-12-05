import type {
  InvokeOutcome,
  QuickenHelperApi,
} from "../../shared/ipc/bridge-api";
import type { RendererMethod } from "../../shared/ipc/channels";
import { isJsonObject } from "../../shared/protocol/json-rpc";
import {
  ErrorCode,
  type DefinitionReloadResult,
  type DefinitionStatusResult,
  type ProfileGetResult,
  type ProfileSetParams,
  type ValidationResultDocument,
  type VersionsListResult,
} from "../../shared/protocol/v1-methods";
import type { SettingsApi } from "./settingsApi";

/** A check of one member value. */
type Check = (value: unknown) => boolean;

const isString: Check = (value) => typeof value === "string";
const isNumber: Check = (value) => typeof value === "number";
const isBoolean: Check = (value) => typeof value === "boolean";

/** Return a check that accepts an array whose every item passes `item`. */
function arrayOf(item: Check): Check {
  return (value) => Array.isArray(value) && value.every((entry) => item(entry));
}

/** Return a check that accepts an object whose named members pass their checks. */
function objectWith(members: Readonly<Record<string, Check>>): Check {
  return (value) => {
    if (!isJsonObject(value)) {
      return false;
    }
    const present = new Map(Object.entries(value));
    return Object.entries(members).every(([key, check]) =>
      check(present.get(key)),
    );
  };
}

const isValidation = objectWith({
  valid: isBoolean,
  issues: arrayOf(
    objectWith({ code: isString, element_path: isString, reason: isString }),
  ),
});
const isVersion = objectWith({
  content_hash: isString,
  recorded_at: isString,
  category_count: isNumber,
  group_count: isNumber,
  source: isString,
});
const isProfile = objectWith({
  schema_version: isNumber,
  children: arrayOf(
    objectWith({ label: isString, gender: isString, birth_date: isString }),
  ),
  celebration_dates: arrayOf(objectWith({ month: isNumber, day: isNumber })),
});

const checkStatus = objectWith({
  active: isVersion,
  working_copy_path: isString,
  last_validation: isValidation,
});
const checkReload = objectWith({
  accepted: isBoolean,
  active: isVersion,
  validation: isValidation,
});
const checkVersions = objectWith({ versions: arrayOf(isVersion) });
const checkProfileGet = objectWith({
  profile: isProfile,
  validation: isValidation,
});
const checkProfileSet = objectWith({ profile: isProfile });

/** Return whether `value` has the shape of a `categories.definition.status` result. */
function isStatusResult(value: unknown): value is DefinitionStatusResult {
  return checkStatus(value);
}

/** Return whether `value` has the shape of a `categories.definition.reload` result. */
function isReloadResult(value: unknown): value is DefinitionReloadResult {
  return checkReload(value);
}

/** Return whether `value` has the shape of a validation result. */
function isValidationResult(value: unknown): value is ValidationResultDocument {
  return isValidation(value);
}

/** Return whether `value` has the shape of a `categories.versions.list` result. */
function isVersionsResult(value: unknown): value is VersionsListResult {
  return checkVersions(value);
}

/** Return whether `value` has the shape of a `categories.profile.get` result. */
function isProfileGetResult(value: unknown): value is ProfileGetResult {
  return checkProfileGet(value);
}

/** Return whether `value` has the shape of a `categories.profile.set` result. */
function isProfileSetResult(value: unknown): value is ProfileSetParams {
  return checkProfileSet(value);
}

/** Return the -32603 outcome used for a rejected call or an unexpected result. */
function internalError<T>(message: string): InvokeOutcome<T> {
  return { ok: false, error: { code: ErrorCode.internalError, message } };
}

/**
 * Invoke `method` and pass through a failure, or a result that passes `guard`; a
 * rejected invocation or any other result becomes internal error -32603.
 */
async function call<T>(
  bridge: QuickenHelperApi,
  method: RendererMethod,
  params: unknown,
  guard: (value: unknown) => value is T,
): Promise<InvokeOutcome<T>> {
  let outcome: InvokeOutcome<unknown>;
  try {
    outcome = await bridge.invoke(method, params);
  } catch {
    return internalError("The settings request could not be sent.");
  }
  if (!outcome.ok) {
    return outcome;
  }
  // The shape check is what makes the typed result trustworthy for the view.
  const result = outcome.result;
  return guard(result)
    ? { ok: true, result }
    : internalError(`Unexpected result from ${method}.`);
}

/**
 * Map the preload bridge to the settings port. This is the only settings module that
 * knows the shell client signature.
 *
 * @param bridge The bridge object the shell exposes to the renderer.
 * @returns The port the settings view consumes.
 */
export function createSettingsApiAdapter(
  bridge: QuickenHelperApi,
): SettingsApi {
  return {
    definitionStatus: () =>
      call(bridge, "categories.definition.status", {}, isStatusResult),
    reloadDefinition: () =>
      call(bridge, "categories.definition.reload", {}, isReloadResult),
    definitionValidation: () =>
      call(bridge, "categories.definition.validation", {}, isValidationResult),
    listVersions: () =>
      call(bridge, "categories.versions.list", {}, isVersionsResult),
    getProfile: () =>
      call(bridge, "categories.profile.get", {}, isProfileGetResult),
    setProfile: (params) =>
      call(bridge, "categories.profile.set", params, isProfileSetResult),
  };
}
