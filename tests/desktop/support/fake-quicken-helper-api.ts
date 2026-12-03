import type {
  InvokeOutcome,
  ProtocolNotification,
  QuickenHelperApi,
  SidecarStatus,
} from "../../../desktop/shared/ipc/bridge-api";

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
    () => Promise.resolve({ ok: true, result: { task_id: "t" } }),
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
