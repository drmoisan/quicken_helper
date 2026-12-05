import type {
  InvokeOutcome,
  ProtocolNotification,
  QuickenHelperApi,
  SidecarStatus,
} from "../../../desktop/shared/ipc/bridge-api";
import type {
  RetailerSyncCommand,
  RetailerSyncStatus,
} from "../../../desktop/shared/retailer-sync/sync-command";

/**
 * Return the idle status with no recorded sync that the fake reports for `command`.
 *
 * @param command The retailer sync command.
 * @returns A status that passes `isRetailerSyncStatus`.
 */
export function idleRetailerStatus(
  command: RetailerSyncCommand,
): RetailerSyncStatus {
  return {
    retailer: command.retailer,
    state: "idle",
    lastOutcome: "none",
    lastSyncedAt: null,
    ordersImported: null,
  };
}

/**
 * Return the default `invoke` result of `method`: empty orders lists for the two orders
 * list methods, an empty retailer list for `orders.sync.status`, an empty rule list and a
 * zero cost summary for the two categorize list methods, and a task reference for every
 * other method.
 *
 * @param method The invoked method name.
 * @returns The result the fake resolves with.
 */
function defaultResult(method: string): unknown {
  if (method === "orders.list") {
    return { orders: [] };
  }
  if (method === "orders.match.list") {
    return { matches: [], reviews: [], candidates: [] };
  }
  if (method === "orders.sync.status") {
    return { retailers: [] };
  }
  if (method === "categorize.rules.list") {
    return { rules: [] };
  }
  if (method === "categorize.cost.summary") {
    return {
      runs: [],
      total: {
        input_tokens: 0,
        output_tokens: 0,
        cache_creation_input_tokens: 0,
        cache_read_input_tokens: 0,
        cost: "0",
        unpriced_run_count: 0,
      },
    };
  }
  return { task_id: "t" };
}

/**
 * Fake `window.quickenHelper`: `invoke`, `getStatus`, and the dialogs are Jest mocks;
 * `getStatus` resolves with `status` by default; `emitStatus` and `emitNotification` call
 * the registered listeners.
 */
export class FakeQuickenHelperApi implements QuickenHelperApi {
  readonly statusListeners = new Set<(status: SidecarStatus) => void>();
  readonly notificationListeners = new Set<
    (notification: ProtocolNotification) => void
  >();
  readonly invoke = jest.fn<Promise<InvokeOutcome<unknown>>, [string, unknown]>(
    (method) => Promise.resolve({ ok: true, result: defaultResult(method) }),
  );
  readonly openFile = jest.fn(() => Promise.resolve(null));
  readonly saveFile = jest.fn(() => Promise.resolve(null));
  status: SidecarStatus = { state: "stopped" };
  readonly getStatus = jest.fn<Promise<SidecarStatus>, []>(() =>
    Promise.resolve(this.status),
  );

  readonly retailerSyncListeners = new Set<
    (status: RetailerSyncStatus) => void
  >();
  readonly retailerSync = jest.fn<
    Promise<InvokeOutcome<RetailerSyncStatus>>,
    [RetailerSyncCommand]
  >((command) =>
    Promise.resolve({ ok: true, result: idleRetailerStatus(command) }),
  );

  readonly onRetailerSyncStatus = (
    listener: (status: RetailerSyncStatus) => void,
  ): (() => void) => {
    this.retailerSyncListeners.add(listener);
    return () => {
      this.retailerSyncListeners.delete(listener);
    };
  };

  readonly onStatus = (
    listener: (status: SidecarStatus) => void,
  ): (() => void) => {
    this.statusListeners.add(listener);
    return () => {
      this.statusListeners.delete(listener);
    };
  };

  readonly onNotification = (
    listener: (notification: ProtocolNotification) => void,
  ): (() => void) => {
    this.notificationListeners.add(listener);
    return () => {
      this.notificationListeners.delete(listener);
    };
  };

  emitStatus(status: SidecarStatus): void {
    for (const listener of [...this.statusListeners]) {
      listener(status);
    }
  }

  emitRetailerSyncStatus(status: RetailerSyncStatus): void {
    for (const listener of [...this.retailerSyncListeners]) {
      listener(status);
    }
  }

  emitNotification(notification: ProtocolNotification): void {
    for (const listener of [...this.notificationListeners]) {
      listener(notification);
    }
  }
}
