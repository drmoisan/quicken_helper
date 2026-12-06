import type { JSX } from "react";

import {
  RetailerSyncHost,
  type RetailerSourcePanelProps,
} from "../retailer-sync/RetailerSyncPanel";

/** The order source id of the Target sync panel. */
export const TARGET_SOURCE_ID = "target";

/** The display label of the Target sync panel. */
export const TARGET_SOURCE_LABEL = "Target";

/**
 * The Target order source panel: the retailer sync panel for `target`.
 *
 * @param props The order source panel properties.
 * @returns The panel region.
 */
export function TargetSyncPanel({
  onImported,
}: RetailerSourcePanelProps): JSX.Element {
  return (
    <RetailerSyncHost
      retailer="target"
      label={TARGET_SOURCE_LABEL}
      onImported={onImported}
    />
  );
}
