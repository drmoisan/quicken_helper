import { useEffect, useState, type JSX } from "react";

import {
  getQuickenHelperApi,
  hasQuickenHelperApi,
} from "./api/quicken-helper-client";
import {
  createSidecarStatusStore,
  type SidecarStatusStore,
} from "./api/sidecar-status-store";
import { SidecarStatusBanner } from "./components/sidecar-status-banner";
import { ConvertViewHost } from "./convert/ConvertViewHost";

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
 * The application root: a main landmark that holds the page heading and, inside the
 * desktop shell, the sidecar status banner.
 *
 * @param props The component properties.
 * @returns The rendered application root.
 */
export function App({ title, statusStore }: AppProps): JSX.Element {
  const store = useStatusStore(statusStore);
  return (
    <main>
      <h1>{title}</h1>
      {store === null ? null : <SidecarStatusBanner store={store} />}
      <ConvertViewHost />
    </main>
  );
}
