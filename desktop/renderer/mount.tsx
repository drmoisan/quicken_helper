import { StrictMode } from "react";
import { createRoot, type Root } from "react-dom/client";

import { App } from "./app";

/** The title shown in the application heading. */
export const applicationTitle = "Quicken Helper";

/**
 * Create a React root in `container` and render the application into it.
 *
 * @param container The element that hosts the application, or null when it is missing.
 * @returns The React root, so the caller can unmount it.
 * @throws {Error} When `container` is null, which means the "#root" element is missing.
 */
export function mountApp(container: HTMLElement | null): Root {
  if (container === null) {
    throw new Error('The renderer host element "#root" was not found.');
  }
  const root = createRoot(container);
  root.render(
    <StrictMode>
      <App title={applicationTitle} />
    </StrictMode>,
  );
  return root;
}
