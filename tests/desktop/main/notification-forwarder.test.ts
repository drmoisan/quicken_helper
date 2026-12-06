import { createNotificationForwarder } from "../../../desktop/main/notification-forwarder";
import {
  CHANNEL_NOTIFICATION,
  CHANNEL_RETAILER_SYNC_STATUS,
  CHANNEL_STATUS,
} from "../../../desktop/shared/ipc/channels";

/** A fake webContents that records sends and can be destroyed. */
function createTarget(): {
  destroyed: boolean;
  isDestroyed: () => boolean;
  send: jest.Mock;
} {
  const target = {
    destroyed: false,
    isDestroyed: () => target.destroyed,
    send: jest.fn(),
  };
  return target;
}

describe("createNotificationForwarder", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("forwards a notification payload on CHANNEL_NOTIFICATION", () => {
    // Arrange
    const target = createTarget();
    const forwarder = createNotificationForwarder(target);
    const params = { task_id: "t", fraction: 0.5, message: "Reading" };

    // Act
    forwarder.forwardNotification({
      jsonrpc: "2.0",
      method: "task.progress",
      params,
    });

    // Assert
    expect(target.send).toHaveBeenCalledWith(CHANNEL_NOTIFICATION, {
      method: "task.progress",
      params,
    });
  });

  it("does not forward a notification outside the v1 set", () => {
    // Arrange
    const target = createTarget();
    const forwarder = createNotificationForwarder(target);

    // Act
    forwarder.forwardNotification({
      jsonrpc: "2.0",
      method: "system.debug",
      params: {},
    });

    // Assert
    expect(target.send).not.toHaveBeenCalled();
  });

  it("forwards a status on CHANNEL_STATUS", () => {
    // Arrange
    const target = createTarget();
    const forwarder = createNotificationForwarder(target);

    // Act
    forwarder.forwardStatus({ state: "degraded", missedPings: 1 });

    // Assert
    expect(target.send).toHaveBeenCalledWith(CHANNEL_STATUS, {
      state: "degraded",
      missedPings: 1,
    });
  });

  it("forwards a retailer sync status on CHANNEL_RETAILER_SYNC_STATUS", () => {
    // Arrange
    const target = createTarget();
    const forwarder = createNotificationForwarder(target);
    const status = {
      retailer: "target",
      state: "error",
      reason: "load_failed",
    } as const;

    // Act
    forwarder.forwardRetailerSyncStatus(status);
    target.destroyed = true;
    forwarder.forwardRetailerSyncStatus(status);

    // Assert
    expect(target.send.mock.calls).toEqual([
      [CHANNEL_RETAILER_SYNC_STATUS, status],
    ]);
  });

  it("drops sends once the window is destroyed", () => {
    // Arrange
    const target = createTarget();
    const forwarder = createNotificationForwarder(target);
    target.destroyed = true;

    // Act
    forwarder.forwardStatus({ state: "stopped" });
    forwarder.forwardNotification({
      jsonrpc: "2.0",
      method: "task.finished",
      params: { task_id: "t", outcome: "succeeded", result: {} },
    });

    // Assert
    expect(target.send).not.toHaveBeenCalled();
  });
});
