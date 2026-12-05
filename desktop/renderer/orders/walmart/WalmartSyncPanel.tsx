import type { JSX } from "react";

import {
  RetailerSyncHost,
  type RetailerSourcePanelProps,
} from "../retailer-sync/RetailerSyncPanel";

/** The order source id of the Walmart sync panel. */
export const WALMART_SOURCE_ID = "walmart";

/** The display label of the Walmart sync panel. */
export const WALMART_SOURCE_LABEL = "Walmart";

/**
 * The Walmart order source panel: the retailer sync panel for `walmart`.
 *
 * @param props The order source panel properties.
 * @returns The panel region.
 */
export function WalmartSyncPanel({
  onImported,
}: RetailerSourcePanelProps): JSX.Element {
  return (
    <RetailerSyncHost
      retailer="walmart"
      label={WALMART_SOURCE_LABEL}
      onImported={onImported}
    />
  );
}
