import { useSyncExternalStore, type JSX } from "react";

import type {
  SidecarStatusStore,
  StatusSnapshot,
} from "../api/sidecar-status-store";

/** Properties of SidecarStatusBanner. */
export interface SidecarStatusBannerProps {
  readonly store: SidecarStatusStore;
}

/**
 * Return the banner text of a status.
 *
 * @param status The status, or null before the first status arrives.
 * @returns The text.
 */
export function describeStatus(status: StatusSnapshot | null): string {
  if (status === null) {
    return "Connecting to the sidecar.";
  }
  switch (status.state) {
    case "stopped":
      return "The sidecar is stopped.";
    case "stopping":
      return "The sidecar is stopping.";
    case "starting":
    case "handshaking":
      return `Starting the sidecar (attempt ${String(status.attempt)}).`;
    case "ready":
      return `The sidecar is ready (protocol ${status.protocolVersion}, sidecar ${status.sidecarVersion}).`;
    case "degraded":
      return `The sidecar is not responding (${String(status.missedPings)} missed health check).`;
    case "restarting":
      return `Restarting the sidecar (attempt ${String(status.attempt)}, reason ${status.reason}). Running tasks were cancelled.`;
    case "fatal":
      return `The sidecar stopped (reason ${status.reason}): ${status.detail}`;
    case "unavailable":
      return `The sidecar status is unavailable: ${status.detail}`;
  }
}

/**
 * Show the sidecar status. A fatal or unavailable status is an alert; every other status
 * is a polite status message.
 *
 * @param props The status store.
 * @returns The banner.
 */
export function SidecarStatusBanner({
  store,
}: SidecarStatusBannerProps): JSX.Element {
  const status = useSyncExternalStore(store.subscribe, store.getSnapshot);
  const state = status?.state ?? "connecting";
  const isAlert = state === "fatal" || state === "unavailable";
  return (
    <div role={isAlert ? "alert" : "status"} data-state={state}>
      {describeStatus(status)}
    </div>
  );
}
