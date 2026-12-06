import { useState, type JSX } from "react";

import {
  getQuickenHelperApi,
  hasQuickenHelperApi,
} from "../api/quicken-helper-client";
import type { ProbeApi } from "./probeApi";
import { createProbeApiAdapter } from "./probeApiAdapter";
import { ProbeView } from "./ProbeView";

/**
 * Mount the Probe view over the preload bridge. Outside the desktop shell, where the
 * bridge is absent, it renders nothing.
 *
 * @returns The Probe view, or null outside the desktop shell.
 */
export function ProbeViewHost(): JSX.Element | null {
  const [api] = useState<ProbeApi | null>(() =>
    hasQuickenHelperApi(window)
      ? createProbeApiAdapter(getQuickenHelperApi(window))
      : null,
  );
  return api === null ? null : <ProbeView api={api} />;
}
