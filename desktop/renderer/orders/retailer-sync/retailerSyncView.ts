/**
 * Pure mapping of a retailer sync status and its `orders.sync.status` entry to the text and
 * actions of the retailer panel (spec `### Renderer panels`). No function here reads the
 * bridge, the clock, or React state.
 */
import type {
  NotImportedEntry,
  SyncStatusEntry,
} from "../../../shared/protocol/v1-methods";
import type {
  SyncErrorReason,
  SyncPhase,
  SyncState,
} from "../../../shared/retailer-sync/sync-state";

/** An action button of the retailer panel. */
export type RetailerSyncAction = "Sync now" | "Show window" | "Cancel";

/** The label, detail sentence, and actions of one sync state. */
export interface RetailerSyncStateView {
  readonly label: string;
  readonly detail: string;
  readonly actions: readonly RetailerSyncAction[];
}

/** One not-imported order as the panel lists it. */
export interface NotImportedRow {
  readonly orderIdentifier: string;
  readonly reason: string;
  /** The stated amounts that are present, for example `subtotal 9.00, total 9.50`. */
  readonly amounts: string;
}

/** Why the `orders.sync.status` read failed: busy (-32007) or any other failure. */
export type SyncStatusReadError = "busy" | "failed";

/** The label of each sync state. */
const STATE_LABELS: Readonly<Record<SyncState["state"], string>> = {
  idle: "idle",
  syncing: "syncing",
  login_required: "login required",
  challenge_shown: "challenge shown",
  error: "error",
};

/** The detail sentence of each phase of a running sync. */
const PHASE_SENTENCES: Readonly<Record<SyncPhase, string>> = {
  navigating: "The order history is loading in the hidden retailer window.",
  capturing: "The order history is being read.",
  submitting: "The orders are being imported.",
  waiting_for_sidecar: "The import waits for another task to finish.",
};

/** The sentence of each error reason. */
const ERROR_SENTENCES: Readonly<Record<SyncErrorReason, string>> = {
  no_expected_payload: "The order history page did not provide any order data.",
  unknown_shape:
    "The order data has an unknown shape, so no order was imported.",
  debugger_detached:
    "Reading the retailer window stopped before the sync finished.",
  navigation_blocked:
    "The retailer window tried to open a page outside the retailer's site.",
  load_failed: "A retailer page could not be loaded.",
  sidecar_unavailable: "The helper could not import the orders.",
  window_closed: "The retailer window was closed during the sync.",
  capture_limit_exceeded:
    "The order history exceeded the capture limit, so nothing was imported.",
};

/** The idle sentence of each last outcome. */
const IDLE_SENTENCES: Readonly<
  Record<Extract<SyncState, { state: "idle" }>["lastOutcome"], string>
> = {
  none: "No sync has run since the application started.",
  succeeded: "The last sync finished.",
  cancelled: "The last sync was cancelled.",
};

/** The sentence shown when the `orders.sync.status` read fails. */
export const STATUS_READ_SENTENCES: Readonly<
  Record<SyncStatusReadError, string>
> = {
  busy: "The sync status is unavailable while another task runs.",
  failed: "The sync status could not be read.",
};

/**
 * Return the sentence of an error reason.
 *
 * @param reason The error reason code.
 * @returns The sentence the panel shows for the reason.
 */
export function errorSentence(reason: SyncErrorReason): string {
  // The record has one entry per reason of the closed union.
  const { [reason]: sentence } = ERROR_SENTENCES;
  return sentence;
}

/**
 * Return the label, detail sentence, and actions of `state`: `Sync now` in `idle` and
 * `error`, `Cancel` in `syncing` and in a paused state, and `Show window` in a paused
 * state whose window is hidden.
 *
 * @param state The retailer's sync state.
 * @returns The panel view of the state.
 */
export function viewOfState(state: SyncState): RetailerSyncStateView {
  const label = STATE_LABELS[state.state];
  switch (state.state) {
    case "idle":
      return {
        label,
        detail: IDLE_SENTENCES[state.lastOutcome],
        actions: ["Sync now"],
      };
    case "error":
      return {
        label,
        detail: errorSentence(state.reason),
        actions: ["Sync now"],
      };
    case "syncing":
      return {
        label,
        detail: PHASE_SENTENCES[state.phase],
        actions: ["Cancel"],
      };
    case "login_required":
    case "challenge_shown": {
      const detail =
        state.state === "login_required"
          ? "The retailer asks for a login in the retailer window."
          : "The retailer shows a verification page in the retailer window.";
      return {
        label,
        detail,
        actions: state.windowVisible ? ["Cancel"] : ["Show window", "Cancel"],
      };
    }
  }
}

/**
 * Return the sentence of the last successful sync: its time and the number of orders it
 * created or updated.
 *
 * @param entry The retailer's `orders.sync.status` entry, or null before it is read.
 * @returns The sentence.
 */
export function lastSyncSentence(entry: SyncStatusEntry | null): string {
  const at = entry?.last_success_at ?? null;
  const result = entry?.last_result ?? null;
  if (at === null || result === null) {
    return "No successful sync is recorded.";
  }
  const imported = result.orders_created + result.orders_updated;
  return `Last successful sync: ${at}. Orders imported: ${String(imported)}.`;
}

/**
 * Return the stated amounts of a not-imported entry that are present, in a fixed order.
 *
 * @param stated The stated amounts.
 * @returns The amounts text, or `no stated amounts`.
 */
function statedAmountsText(stated: NotImportedEntry["stated"]): string {
  const parts = Object.entries(stated)
    .filter((pair): pair is [string, string] => pair[1] !== null)
    .map(([name, amount]) => `${name} ${amount}`);
  return parts.length === 0 ? "no stated amounts" : parts.join(", ");
}

/**
 * Return the not-imported orders of the last successful sync as panel rows.
 *
 * @param entry The retailer's `orders.sync.status` entry, or null before it is read.
 * @returns One row per not-imported entry, in report order.
 */
export function notImportedRows(
  entry: SyncStatusEntry | null,
): readonly NotImportedRow[] {
  return (entry?.last_result?.not_imported ?? []).map((item) => ({
    orderIdentifier: item.order_identifier,
    reason: item.reason,
    amounts: statedAmountsText(item.stated),
  }));
}
