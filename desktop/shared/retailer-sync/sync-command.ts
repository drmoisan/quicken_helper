/**
 * The renderer-to-main sync command and the main-to-renderer status object, with the
 * shape guards the preload bridge and the IPC handler apply (spec `### Renderer-to-main
 * sync control`, rule S6). The status guard accepts only the exact key set of its state,
 * so a status that carries a body, a URL, or free text is never delivered.
 */
import { isJsonObject } from "../protocol/json-rpc";
import type { SyncRetailer } from "../protocol/v1-methods";
import type { SyncState } from "./sync-state";

/** Every retailer the session sync supports. */
export const RETAILERS: readonly SyncRetailer[] = ["target", "walmart"];

/** The actions of a renderer sync command. */
export const SYNC_ACTIONS = [
  "start",
  "cancel",
  "show_window",
  "get_status",
] as const;

/** One action of a renderer sync command. */
export type SyncAction = (typeof SYNC_ACTIONS)[number];

/** A command sent on `quicken-helper:retailer-sync`. */
export interface RetailerSyncCommand {
  readonly action: SyncAction;
  readonly retailer: SyncRetailer;
}

/** The status object sent on `quicken-helper:retailer-sync-status`. */
export type RetailerSyncStatus = SyncState & {
  readonly retailer: SyncRetailer;
};

const ORIGINS: ReadonlySet<unknown> = new Set(["startup", "user"]);
const PHASES: ReadonlySet<unknown> = new Set([
  "navigating",
  "capturing",
  "submitting",
  "waiting_for_sidecar",
]);
const LAST_OUTCOMES: ReadonlySet<unknown> = new Set([
  "none",
  "succeeded",
  "cancelled",
]);
const ERROR_REASONS: ReadonlySet<unknown> = new Set([
  "no_expected_payload",
  "unknown_shape",
  "debugger_detached",
  "navigation_blocked",
  "load_failed",
  "sidecar_unavailable",
  "window_closed",
  "capture_limit_exceeded",
]);

// A UTC date-time in the `Date.prototype.toISOString` form that the injected clock gives.
const DATE_TIME_PATTERN = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/;

/** A validator of one status field value. */
type FieldCheck = (value: unknown) => boolean;

const isBoolean: FieldCheck = (value) => typeof value === "boolean";
const isCount: FieldCheck = (value) =>
  typeof value === "number" && Number.isInteger(value) && value >= 0;
const isOrigin: FieldCheck = (value) => ORIGINS.has(value);

// The exact field set of each state besides `retailer` and `state`, with each field's check.
const STATE_FIELDS: ReadonlyMap<
  unknown,
  ReadonlyMap<string, FieldCheck>
> = new Map<unknown, ReadonlyMap<string, FieldCheck>>([
  [
    "idle",
    new Map<string, FieldCheck>([
      ["lastOutcome", (value) => LAST_OUTCOMES.has(value)],
      [
        "lastSyncedAt",
        (value) =>
          value === null ||
          (typeof value === "string" && DATE_TIME_PATTERN.test(value)),
      ],
      ["ordersImported", (value) => value === null || isCount(value)],
    ]),
  ],
  [
    "syncing",
    new Map<string, FieldCheck>([
      ["origin", isOrigin],
      ["phase", (value) => PHASES.has(value)],
      ["captureCount", isCount],
    ]),
  ],
  [
    "login_required",
    new Map<string, FieldCheck>([
      ["origin", isOrigin],
      ["windowVisible", isBoolean],
      ["fillOffered", isBoolean],
      ["fillAttempted", isBoolean],
    ]),
  ],
  [
    "challenge_shown",
    new Map<string, FieldCheck>([
      ["origin", isOrigin],
      ["windowVisible", isBoolean],
    ]),
  ],
  [
    "error",
    new Map<string, FieldCheck>([
      ["reason", (value) => ERROR_REASONS.has(value)],
    ]),
  ],
]);

/**
 * Return true when `value` is a supported retailer identifier.
 *
 * @param value The candidate value.
 * @returns Whether the value is `target` or `walmart`.
 */
export function isSyncRetailer(value: unknown): value is SyncRetailer {
  return RETAILERS.some((retailer) => retailer === value);
}

/**
 * Return true when `value` is a sync action.
 *
 * @param value The candidate value.
 * @returns Whether the value is one of SYNC_ACTIONS.
 */
export function isSyncAction(value: unknown): value is SyncAction {
  return SYNC_ACTIONS.some((action) => action === value);
}

/**
 * Return true when `value` is a command with exactly `action` and `retailer` from their
 * literal sets.
 *
 * @param value The candidate payload.
 * @returns Whether the payload is a RetailerSyncCommand.
 */
export function isRetailerSyncCommand(
  value: unknown,
): value is RetailerSyncCommand {
  if (!isJsonObject(value)) {
    return false;
  }
  const keys = Object.keys(value);
  return (
    keys.length === 2 &&
    isSyncAction(value.action) &&
    isSyncRetailer(value.retailer)
  );
}

/**
 * Return true when `value` is a status object with exactly the keys of its state and
 * enumerated, boolean, date-time, or integer values only.
 *
 * @param value The candidate payload.
 * @returns Whether the payload is a RetailerSyncStatus.
 */
export function isRetailerSyncStatus(
  value: unknown,
): value is RetailerSyncStatus {
  if (!isJsonObject(value) || !isSyncRetailer(value.retailer)) {
    return false;
  }
  const fields = STATE_FIELDS.get(value.state);
  if (fields === undefined) {
    return false;
  }
  // Every key must be `retailer`, `state`, or a field of this state with a valid value,
  // and every field of the state must be present.
  const entries = Object.entries(value).filter(
    ([key]) => key !== "retailer" && key !== "state",
  );
  return (
    entries.length === fields.size &&
    entries.every(([key, fieldValue]) => fields.get(key)?.(fieldValue) === true)
  );
}
