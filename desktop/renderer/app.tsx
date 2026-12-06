import { useEffect, useState, type JSX } from "react";

import {
  getQuickenHelperApi,
  hasQuickenHelperApi,
} from "./api/quicken-helper-client";
import {
  createSidecarStatusStore,
  type SidecarStatusStore,
} from "./api/sidecar-status-store";
import {
  createCategorizeApi,
  type CategorizeApi,
} from "./categorize/categorizeApi";
import { CategorizeView } from "./categorize/CategorizeView";
import { SidecarStatusBanner } from "./components/sidecar-status-banner";
import { ConvertViewHost } from "./convert/ConvertViewHost";
import { GroceryReportHost } from "./grocery/GroceryReportHost";
import {
  createMergeApi,
  MergeApiProvider,
  type MergeApi,
} from "./merge/mergeApi";
import { MergeView } from "./merge/MergeView";
import { OrdersView } from "./orders/OrdersView";
import { ProbeViewHost } from "./probe/ProbeViewHost";
import { ReviewView } from "./review/ReviewView";
import { SettingsViewHost } from "./settings/SettingsViewHost";

/** Properties of the application root component. */
export interface AppProps {
  /** The text of the page heading. */
  readonly title: string;
  /** The status store; when omitted, one is created over the bridge if it is present. */
  readonly statusStore?: SidecarStatusStore;
}

/**
 * Return the supplied store, or a store this component owns over the preload bridge, or
 * null outside the desktop shell. An owned store is disposed on unmount.
 */
function useStatusStore(
  supplied: SidecarStatusStore | undefined,
): SidecarStatusStore | null {
  const [owned] = useState<SidecarStatusStore | null>(() =>
    supplied === undefined && hasQuickenHelperApi(window)
      ? createSidecarStatusStore(getQuickenHelperApi(window))
      : null,
  );
  useEffect(
    () => () => {
      owned?.dispose();
    },
    [owned],
  );
  return supplied ?? owned;
}

/**
 * Return the Merge port over the preload bridge and the banner's status store (MD19), or
 * null when there is no store or no bridge. The port is built once per mount.
 */
function useMergePort(store: SidecarStatusStore | null): MergeApi | null {
  const [port] = useState<MergeApi | null>(() =>
    store !== null && hasQuickenHelperApi(window)
      ? createMergeApi(getQuickenHelperApi(window), store)
      : null,
  );
  return port;
}

/**
 * Return the Categorize port over the preload bridge, or null outside the desktop shell.
 * The port is built once per mount and registers no listener.
 */
function useCategorizePort(): CategorizeApi | null {
  const [port] = useState<CategorizeApi | null>(() =>
    hasQuickenHelperApi(window)
      ? createCategorizeApi(getQuickenHelperApi(window))
      : null,
  );
  return port;
}

/**
 * The application root: a main landmark that holds the page heading and, inside the
 * desktop shell, the sidecar status banner, the Convert, QDX Probe, Merge, Orders,
 * Review, Categorize, and Grocery Report views, and the settings view.
 *
 * @param props The component properties.
 * @returns The rendered application root.
 */
export function App({ title, statusStore }: AppProps): JSX.Element {
  const store = useStatusStore(statusStore);
  const mergePort = useMergePort(store);
  const categorizePort = useCategorizePort();
  return (
    <main>
      <h1>{title}</h1>
      {store === null ? null : <SidecarStatusBanner store={store} />}
      <ConvertViewHost />
      <ProbeViewHost />
      {mergePort === null ? null : (
        <MergeApiProvider api={mergePort}>
          <MergeView />
          <OrdersView />
          <ReviewView />
        </MergeApiProvider>
      )}
      {categorizePort === null ? null : <CategorizeView api={categorizePort} />}
      <GroceryReportHost />
      <SettingsViewHost />
    </main>
  );
}
