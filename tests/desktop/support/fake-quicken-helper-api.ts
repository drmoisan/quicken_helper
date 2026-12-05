import type {
  InvokeOutcome,
  ProtocolNotification,
  QuickenHelperApi,
  SidecarStatus,
} from "../../../desktop/shared/ipc/bridge-api";

/**
 * Return the default `invoke` result of `method`: empty orders lists for the two orders
 * list methods, an empty rule list and a zero cost summary for the two categorize list
 * methods, and a task reference for every other method.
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

  emitNotification(notification: ProtocolNotification): void {
    for (const listener of [...this.notificationListeners]) {
      listener(notification);
    }
  }
}
