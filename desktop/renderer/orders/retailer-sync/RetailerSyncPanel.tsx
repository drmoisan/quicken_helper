import { useState, type JSX } from "react";

import type { SyncRetailer } from "../../../shared/protocol/v1-methods";
import {
  getQuickenHelperApi,
  hasQuickenHelperApi,
} from "../../api/quicken-helper-client";
import {
  lastSyncSentence,
  notImportedRows,
  STATUS_READ_SENTENCES,
  viewOfState,
  type RetailerSyncAction,
} from "./retailerSyncView";
import { StoredLoginForm } from "./StoredLoginForm";
import { useRetailerSync, type RetailerSyncApi } from "./useRetailerSync";

/** Properties of RetailerSyncPanel. */
export interface RetailerSyncPanelProps {
  readonly api: RetailerSyncApi;
  readonly retailer: SyncRetailer;
  /** The display label; the panel is a region named by it. */
  readonly label: string;
  readonly onImported: () => void;
}

/** The command each action button sends. */
const ACTION_COMMANDS: Readonly<
  Record<RetailerSyncAction, "start" | "show_window" | "cancel">
> = {
  "Sync now": "start",
  "Show window": "show_window",
  Cancel: "cancel",
};

/**
 * The sync panel of one retailer: the state label and detail sentence, the action buttons
 * of the state, the last successful sync, the not-imported orders of that sync, and the
 * stored-login form.
 *
 * @param props The panel properties.
 * @returns The panel region.
 */
export function RetailerSyncPanel({
  api,
  retailer,
  label,
  onImported,
}: RetailerSyncPanelProps): JSX.Element {
  const model = useRetailerSync(api, retailer, onImported);
  const view = viewOfState(model.status);
  const rows = notImportedRows(model.entry);
  return (
    <section aria-label={label}>
      <h3>{label}</h3>
      <p>{`Status: ${view.label}`}</p>
      <p>{view.detail}</p>
      {model.readError === null ? null : (
        <p>{STATUS_READ_SENTENCES[model.readError]}</p>
      )}
      <p>{lastSyncSentence(model.entry)}</p>
      <ul aria-label={`${label} orders not imported`}>
        {rows.map((row) => (
          <li key={row.orderIdentifier}>
            {`${row.orderIdentifier}: ${row.reason}; stated ${row.amounts}`}
          </li>
        ))}
      </ul>
      {view.actions.map((action) => (
        <button
          key={action}
          type="button"
          onClick={() => {
            const { [action]: command } = ACTION_COMMANDS;
            model.send(command);
          }}
        >
          {action}
        </button>
      ))}
      <StoredLoginForm
        api={api}
        retailer={retailer}
        label={label}
        storePassword={model.entry?.store_password ?? false}
        onChanged={model.refresh}
      />
    </section>
  );
}

/**
 * Properties of a retailer order source panel; structurally equal to
 * `OrderSourcePanelProps` of `sources.ts`, declared here so the panel files do not import
 * the registry that imports them.
 */
export interface RetailerSourcePanelProps {
  readonly onImported: () => void;
}

/** Properties of RetailerSyncHost. */
export interface RetailerSyncHostProps extends RetailerSourcePanelProps {
  readonly retailer: SyncRetailer;
  readonly label: string;
}

/**
 * Mount the retailer panel over the preload bridge. Outside the desktop shell, where the
 * bridge is absent, the region holds one sentence instead.
 *
 * @param props The retailer, its label, and the import callback.
 * @returns The panel region.
 */
export function RetailerSyncHost({
  retailer,
  label,
  onImported,
}: RetailerSyncHostProps): JSX.Element {
  const [api] = useState<RetailerSyncApi | null>(() =>
    hasQuickenHelperApi(window) ? getQuickenHelperApi(window) : null,
  );
  return api ? (
    <RetailerSyncPanel
      api={api}
      retailer={retailer}
      label={label}
      onImported={onImported}
    />
  ) : (
    <section aria-label={label}>
      <p>Retailer sync is available in the desktop application only.</p>
    </section>
  );
}
