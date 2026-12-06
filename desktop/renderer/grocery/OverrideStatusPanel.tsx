import { type JSX } from "react";

import type { GroceryOverridesResult } from "../../shared/protocol/v1-grocery";

/** Properties of the override status panel. */
export interface OverrideStatusPanelProps {
  /** The status from `grocery.overrides.status`, or null before it is loaded. */
  readonly status: GroceryOverridesResult | null;
}

/** Return the sentence that states whether the override table is used. */
function describeTable(status: GroceryOverridesResult): string {
  if (!status.present) {
    return "No override table is present.";
  }
  return status.valid
    ? `Override entries loaded: ${String(status.entry_count)}`
    : "The override table is not valid and is not used.";
}

/**
 * The status of the baseline override table: its path, whether it is present and valid,
 * its entry count, and its validation errors.
 *
 * @param props The component properties.
 * @returns The rendered panel.
 */
export function OverrideStatusPanel({
  status,
}: OverrideStatusPanelProps): JSX.Element {
  return (
    <section aria-label="Baseline override table">
      <h3>Baseline override table</h3>
      {status === null ? (
        <p>The override table status is not loaded.</p>
      ) : (
        <>
          <p>{`Path: ${status.path}`}</p>
          <p>{describeTable(status)}</p>
          {status.errors.length === 0 ? null : (
            <ul aria-label="Override table errors">
              {/* One entry per validation error, in the order the sidecar reported them. */}
              {status.errors.map((error, index) => (
                <li key={`${String(index)}:${error}`}>{error}</li>
              ))}
            </ul>
          )}
        </>
      )}
    </section>
  );
}
