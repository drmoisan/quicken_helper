import type { JSX } from "react";

import type { AlertSeverity, DescribedError } from "./errorMessages";

/** Properties of TaskStatusBar. */
export interface TaskStatusBarProps {
  /** The accessible name of the status region. */
  readonly label: string;
  /** Status lines, shown one per paragraph. */
  readonly statusLines: readonly string[];
  /** The current alert, or null. */
  readonly alert: DescribedError | null;
  /** Whether a task is running; shows progress and Cancel. */
  readonly running: boolean;
  /** Progress fraction, or null for indeterminate progress. */
  readonly fraction: number | null;
  /** The latest progress message. */
  readonly message: string;
  /** Called when the user presses Cancel. */
  readonly onCancel: () => void;
}

/** The visible label of an alert severity. */
function severityLabel(severity: AlertSeverity): string {
  switch (severity) {
    case "fatal":
      return "Fatal error:";
    case "error":
      return "Error:";
    case "warning":
      return "Warning:";
    case "info":
      return "Note:";
  }
}

/**
 * Status text, task progress with Cancel, and the inline alert region (MD10).
 *
 * @param props The status properties.
 * @returns The status bar.
 */
export function TaskStatusBar({
  label,
  statusLines,
  alert,
  running,
  fraction,
  message,
  onCancel,
}: TaskStatusBarProps): JSX.Element {
  return (
    <section aria-label={label}>
      {statusLines.map((line, position) => (
        <p key={String(position)}>{line}</p>
      ))}
      {running ? (
        <div>
          <div
            role="progressbar"
            aria-label="Task progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={
              fraction === null ? undefined : Math.round(fraction * 100)
            }
          />
          <span>{message}</span>
          <button type="button" onClick={onCancel}>
            Cancel
          </button>
        </div>
      ) : null}
      {alert === null ? null : (
        <div role="alert" data-severity={alert.severity}>
          {`${severityLabel(alert.severity)} ${alert.text}`}
        </div>
      )}
    </section>
  );
}
