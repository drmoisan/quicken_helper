import { useState, type JSX } from "react";

import {
  getQuickenHelperApi,
  hasQuickenHelperApi,
} from "../api/quicken-helper-client";
import type { ConvertApi } from "./convertApi";
import { createConvertApiAdapter } from "./convertApiAdapter";
import { ConvertView } from "./ConvertView";

/**
 * Mount the Convert view over the preload bridge. Outside the desktop shell, where the
 * bridge is absent, it renders nothing.
 *
 * @returns The Convert view, or null outside the desktop shell.
 */
export function ConvertViewHost(): JSX.Element | null {
  const [api] = useState<ConvertApi | null>(() =>
    hasQuickenHelperApi(window)
      ? createConvertApiAdapter(getQuickenHelperApi(window))
      : null,
  );
  return api === null ? null : <ConvertView api={api} />;
}
