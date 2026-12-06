/**
 * The start-up sync (spec `### Session sync`, decision D2): once per application run,
 * after the sidecar first reports `ready`, read `orders.sync.status` once and start a sync
 * with origin `startup` for each retailer that has synced successfully before. No timer
 * starts a sync, and a failed status call starts none.
 */
import type { InvokeOutcome, SidecarStatus } from "../../shared/ipc/bridge-api";
import { isJsonObject } from "../../shared/protocol/json-rpc";
import type { SyncRetailer } from "../../shared/protocol/v1-methods";
import { isSyncRetailer } from "../../shared/retailer-sync/sync-command";
import type { SyncEvent } from "../../shared/retailer-sync/sync-state";

/** Collaborators of the start-up routine. */
export interface StartupSyncDeps {
  /** Sends `orders.sync.status`. */
  readonly requestStatus: () => Promise<InvokeOutcome<unknown>>;
  /** Delivers an event to the named retailer's controller. */
  readonly dispatch: (retailer: SyncRetailer, event: SyncEvent) => void;
}

/** The start-up routine, fed with every sidecar status. */
export interface StartupSync {
  /** Report a sidecar lifecycle status; the first `ready` starts the routine. */
  onSidecarStatus(status: SidecarStatus): void;
  /** Resolves when the routine finished, or immediately before it started. */
  readonly done: Promise<void>;
}

/** Return the retailers whose `last_success_at` is a date-time, from a status result. */
function retailersWithSuccess(result: unknown): SyncRetailer[] {
  const entries = isJsonObject(result)
    ? new Map(Object.entries(result)).get("retailers")
    : undefined;
  if (!Array.isArray(entries)) {
    return [];
  }
  const retailers: SyncRetailer[] = [];
  // Keep each well-formed entry whose last success is recorded.
  for (const entry of entries) {
    const fields = isJsonObject(entry)
      ? new Map(Object.entries(entry))
      : new Map<string, unknown>();
    const retailer = fields.get("retailer");
    if (
      isSyncRetailer(retailer) &&
      typeof fields.get("last_success_at") === "string"
    ) {
      retailers.push(retailer);
    }
  }
  return retailers;
}

/**
 * Create the start-up routine.
 *
 * @param deps The status request and the per-retailer dispatch.
 * @returns The routine.
 */
export function createStartupSync(deps: StartupSyncDeps): StartupSync {
  let started = false;
  let done: Promise<void> = Promise.resolve();

  const run = async (): Promise<void> => {
    const outcome = await deps.requestStatus();
    if (!outcome.ok) {
      return;
    }
    // A retailer that never synced successfully is not started at start-up.
    for (const retailer of retailersWithSuccess(outcome.result)) {
      deps.dispatch(retailer, { type: "sync_requested", origin: "startup" });
    }
  };

  return {
    onSidecarStatus: (status) => {
      // Only the first `ready` of the run counts; a later `ready` after a sidecar
      // restart starts nothing.
      if (started || status.state !== "ready") {
        return;
      }
      started = true;
      done = run();
    },
    get done() {
      return done;
    },
  };
}
