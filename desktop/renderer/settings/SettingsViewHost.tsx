import { useState, type JSX } from "react";

import {
  getQuickenHelperApi,
  hasQuickenHelperApi,
} from "../api/quicken-helper-client";
import type { SettingsApi } from "./settingsApi";
import { createSettingsApiAdapter } from "./settingsApiAdapter";
import { SettingsView } from "./SettingsView";

/**
 * Mount the settings view over the preload bridge. Outside the desktop shell, where the
 * bridge is absent, it renders nothing.
 *
 * @returns The settings view, or null outside the desktop shell.
 */
export function SettingsViewHost(): JSX.Element | null {
  const [api] = useState<SettingsApi | null>(() =>
    hasQuickenHelperApi(window)
      ? createSettingsApiAdapter(getQuickenHelperApi(window))
      : null,
  );
  return api === null ? null : <SettingsView api={api} />;
}
