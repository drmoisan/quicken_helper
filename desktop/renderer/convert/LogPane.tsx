import { type JSX } from "react";

/** Properties of the log pane. */
export interface LogPaneProps {
  /** The log lines, rebuilt from the view state. */
  readonly lines: readonly string[];
}

/**
 * The read-only log of the current run.
 *
 * @param props The component properties.
 * @returns The rendered log.
 */
export function LogPane({ lines }: LogPaneProps): JSX.Element {
  return (
    <pre role="log" aria-label="Log">
      {lines.join("\n")}
    </pre>
  );
}
