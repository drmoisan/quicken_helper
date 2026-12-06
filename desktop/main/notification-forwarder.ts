import {
  CHANNEL_NOTIFICATION,
  CHANNEL_RETAILER_SYNC_STATUS,
  CHANNEL_STATUS,
} from "../shared/ipc/channels";
import type { SidecarStatus } from "../shared/ipc/bridge-api";
import type { JsonRpcNotification } from "../shared/protocol/json-rpc";
import type { RetailerSyncStatus } from "../shared/retailer-sync/sync-command";

/** The main window `webContents` methods the forwarder uses. */
export interface ForwardTarget {
  isDestroyed(): boolean;
  send(channel: string, payload: unknown): void;
}

/** Sends protocol notifications and status changes to the renderer. */
export interface NotificationForwarder {
  /** Bound function, safe to pass as a listener. */
  readonly forwardNotification: (notification: JsonRpcNotification) => void;
  /** Bound function, safe to pass as a listener. */
  readonly forwardStatus: (status: SidecarStatus) => void;
  /** Bound function, safe to pass as a listener. */
  readonly forwardRetailerSyncStatus: (status: RetailerSyncStatus) => void;
}

/** The notification names the renderer receives (NotificationMap keys). */
const FORWARDED_NOTIFICATIONS: ReadonlySet<string> = new Set([
  "task.progress",
  "task.finished",
]);

/**
 * Create a forwarder bound to the main window `webContents`.
 *
 * Notifications are sent on CHANNEL_NOTIFICATION as `{ method, params }` and statuses on
 * CHANNEL_STATUS, and retailer sync statuses on CHANNEL_RETAILER_SYNC_STATUS. Sends stop
 * once the window is destroyed, and notification names outside the v1 notification set
 * are not forwarded. These channels carry no renderer sender, so their check is the
 * destination window.
 *
 * @param target The main window `webContents`.
 * @returns The forwarder.
 */
export function createNotificationForwarder(
  target: ForwardTarget,
): NotificationForwarder {
  const send = (channel: string, payload: unknown): void => {
    if (!target.isDestroyed()) {
      target.send(channel, payload);
    }
  };
  return {
    forwardNotification: (notification) => {
      if (FORWARDED_NOTIFICATIONS.has(notification.method)) {
        send(CHANNEL_NOTIFICATION, {
          method: notification.method,
          params: notification.params,
        });
      }
    },
    forwardStatus: (status) => {
      send(CHANNEL_STATUS, status);
    },
    forwardRetailerSyncStatus: (status) => {
      send(CHANNEL_RETAILER_SYNC_STATUS, status);
    },
  };
}
