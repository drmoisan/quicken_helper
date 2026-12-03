import type {
  QuickenHelperApi,
  SidecarStatus,
} from "../../shared/ipc/bridge-api";

/** The status the banner shows: a SidecarStatus, or the failure to read it. */
export type StatusSnapshot =
  SidecarStatus | { readonly state: "unavailable"; readonly detail: string };

/** A status source in the shape `useSyncExternalStore` consumes. */
export interface SidecarStatusStore {
  /** Bound function, so React can call it detached from the store. */
  readonly subscribe: (onChange: () => void) => () => void;
  /** The current status; null until the first status arrives. Bound function. */
  readonly getSnapshot: () => StatusSnapshot | null;
  /** Stop listening to the bridge; later updates are ignored. */
  readonly dispose: () => void;
}

/**
 * Create a status store over the bridge. The initial snapshot comes from `getStatus`
 * unless an `onStatus` update arrives first; a failed `getStatus` becomes `unavailable`.
 *
 * @param api The bridge API.
 * @returns The store.
 */
export function createSidecarStatusStore(
  api: QuickenHelperApi,
): SidecarStatusStore {
  let snapshot: StatusSnapshot | null = null;
  let disposed = false;
  let pushed = false;
  const subscribers = new Set<() => void>();

  const publish = (next: StatusSnapshot): void => {
    if (disposed) {
      return;
    }
    snapshot = next;
    // Notify a copy so a subscriber that unsubscribes during the call is safe.
    for (const onChange of [...subscribers]) {
      onChange();
    }
  };

  const unsubscribeStatus = api.onStatus((status) => {
    pushed = true;
    publish(status);
  });

  void api.getStatus().then(
    (status) => {
      if (!pushed) {
        publish(status);
      }
      return undefined;
    },
    (error: unknown) => {
      if (!pushed) {
        publish({
          state: "unavailable",
          detail: error instanceof Error ? error.message : String(error),
        });
      }
      return undefined;
    },
  );

  return {
    subscribe: (onChange) => {
      subscribers.add(onChange);
      return () => {
        subscribers.delete(onChange);
      };
    },
    getSnapshot: () => snapshot,
    dispose: () => {
      disposed = true;
      subscribers.clear();
      unsubscribeStatus();
    },
  };
}
