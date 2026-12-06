import { useState, type JSX } from "react";

import {
  getQuickenHelperApi,
  hasQuickenHelperApi,
} from "../api/quicken-helper-client";
import type { GroceryApi } from "./groceryApi";
import { createGroceryApiAdapter } from "./groceryApiAdapter";
import { GroceryReportView } from "./GroceryReportView";

/**
 * Mount the grocery report view over the preload bridge. Outside the desktop shell, where
 * the bridge is absent, it renders nothing.
 *
 * @returns The grocery report view, or null outside the desktop shell.
 */
export function GroceryReportHost(): JSX.Element | null {
  const [api] = useState<GroceryApi | null>(() =>
    hasQuickenHelperApi(window)
      ? createGroceryApiAdapter(getQuickenHelperApi(window))
      : null,
  );
  return api === null ? null : <GroceryReportView api={api} />;
}
