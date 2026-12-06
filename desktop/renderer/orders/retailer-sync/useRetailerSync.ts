/**
 * The state of one retailer panel: the retailer's sync status from the main process and its
 * `orders.sync.status` entry from the sidecar. The hook subscribes to status changes, reads
 * the current status once, reads the sync status at mount and each time the retailer's
 * state becomes `idle`, and sends the panel's commands.
 */
import { useCallback, useEffect, useRef, useState } from "react";

import type {
  InvokeOutcome,
  QuickenHelperApi,
} from "../../../shared/ipc/bridge-api";
import {
  ErrorCode,
  type MethodMap,
  type SyncRetailer,
  type SyncStatusEntry,
} from "../../../shared/protocol/v1-methods";
import type {
  RetailerSyncStatus,
  SyncAction,
} from "../../../shared/retailer-sync/sync-command";
import { initialSyncState } from "../../../shared/retailer-sync/sync-state";
import type { SyncStatusReadError } from "./retailerSyncView";

/** The bridge members a retailer panel uses. */
export type RetailerSyncApi = Pick<
  QuickenHelperApi,
  "invoke" | "retailerSync" | "onRetailerSyncStatus"
>;

/** The panel state and commands the hook returns. */
export interface RetailerSyncModel {
  readonly status: RetailerSyncStatus;
  readonly entry: SyncStatusEntry | null;
  readonly readError: SyncStatusReadError | null;
  /** Send a `start`, `cancel`, or `show_window` command for the panel's retailer. */
  readonly send: (action: Exclude<SyncAction, "get_status">) => void;
  /** Read `orders.sync.status` again, for example after the stored login changed. */
  readonly refresh: () => void;
}

/** The `orders.sync.status` result. */
type SyncStatusResult = MethodMap["orders.sync.status"]["result"];

/**
 * Turn a rejected bridge call, which the bridge contract excludes, into a failed outcome.
 *
 * @param call The pending bridge call.
 * @returns The outcome, never a rejection.
 */
function settled<T>(
  call: Promise<InvokeOutcome<T>>,
): Promise<InvokeOutcome<T>> {
  return call.catch((error: unknown): InvokeOutcome<T> => ({
    ok: false,
    error: { code: ErrorCode.internalError, message: String(error) },
  }));
}

/**
 * Call `orders.sync.status`. The result is not re-validated: the sidecar result is pinned
 * to the v1 schema by the contract tests, as `callMethod` of the Merge views states.
 *
 * @param api The bridge members the panel uses.
 * @returns The outcome of the call, never a rejection.
 */
function readSyncStatus(
  api: RetailerSyncApi,
): Promise<InvokeOutcome<SyncStatusResult>>;
function readSyncStatus(api: RetailerSyncApi): Promise<InvokeOutcome<unknown>> {
  return settled(api.invoke("orders.sync.status", {}));
}

/**
 * Return the state and commands of one retailer panel.
 *
 * @param api The bridge members the panel uses.
 * @param retailer The panel's retailer.
 * @param onImported Called when a sync of the retailer finished successfully.
 * @returns The panel model.
 */
export function useRetailerSync(
  api: RetailerSyncApi,
  retailer: SyncRetailer,
  onImported: () => void,
): RetailerSyncModel {
  const [status, setStatus] = useState<RetailerSyncStatus>({
    ...initialSyncState,
    retailer,
  });
  const [entry, setEntry] = useState<SyncStatusEntry | null>(null);
  const [readError, setReadError] = useState<SyncStatusReadError | null>(null);
  // The state value of the previous render, to detect a change into `idle`.
  const previousState = useRef(status.state);

  const refresh = useCallback((): void => {
    void readSyncStatus(api).then((outcome) => {
      if (outcome.ok) {
        setEntry(
          outcome.result.retailers.find((item) => item.retailer === retailer) ??
            null,
        );
        setReadError(null);
      } else {
        setReadError(outcome.error.code === ErrorCode.busy ? "busy" : "failed");
      }
      return undefined;
    });
  }, [api, retailer]);

  const command = useCallback(
    (action: SyncAction): void => {
      void settled(api.retailerSync({ action, retailer })).then((outcome) => {
        // A rejected command leaves the shown status unchanged.
        if (outcome.ok) {
          setStatus(outcome.result);
        }
        return undefined;
      });
    },
    [api, retailer],
  );

  // Subscribe first, so a status sent while `get_status` is pending is not lost.
  useEffect(() => {
    const unsubscribe = api.onRetailerSyncStatus((next) => {
      if (next.retailer === retailer) {
        setStatus(next);
      }
    });
    command("get_status");
    refresh();
    return unsubscribe;
  }, [api, retailer, command, refresh]);

  // A change into `idle` re-reads the sync status, and a successful end refreshes the
  // order list of the Orders view.
  useEffect(() => {
    const entered = previousState.current !== "idle" && status.state === "idle";
    previousState.current = status.state;
    if (!entered) {
      return;
    }
    refresh();
    if (status.lastOutcome === "succeeded") {
      onImported();
    }
  }, [status, refresh, onImported]);

  return { status, entry, readError, send: command, refresh };
}
