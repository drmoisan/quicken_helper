import { type JSX } from "react";

import { CANCELLED_TEXT, describeStatus } from "./convertErrors";
import { outputPathOf, type ConvertState } from "./convertState";

/** Properties of the progress and result panel. */
export interface ProgressPanelProps {
  readonly state: ConvertState;
  readonly onCancel: () => void;
  readonly onConfirmOverwrite: () => void;
  readonly onDeclineOverwrite: () => void;
}

/** The inline success line: the writer label followed by the output path. */
function successLine(state: ConvertState): string {
  const label =
    state.submitted?.outputFormat === "qif"
      ? "Filtered QIF written:"
      : "CSV written:";
  return `${label} ${outputPathOf(state)}`;
}

/**
 * The progress bar and Cancel control of a running task.
 *
 * @param props The component properties.
 * @returns The rendered progress area.
 */
function RunningArea({
  state,
  onCancel,
}: Pick<ProgressPanelProps, "state" | "onCancel">): JSX.Element {
  return (
    <div>
      {/* A null fraction renders an indeterminate bar: the value attribute is absent. */}
      <progress
        aria-label="Conversion progress"
        {...(state.fraction === null ? {} : { value: state.fraction, max: 1 })}
      />
      <span>{state.message}</span>
      {state.phase === "cancelling" ? (
        <span>Cancelling...</span>
      ) : (
        <button type="button" onClick={onCancel}>
          Cancel
        </button>
      )}
    </div>
  );
}

/**
 * The overwrite confirmation shown when the output file exists.
 *
 * @param props The component properties.
 * @returns The rendered confirmation.
 */
function OverwritePrompt({
  prompt,
  onConfirm,
  onDecline,
}: {
  readonly prompt: string;
  readonly onConfirm: () => void;
  readonly onDecline: () => void;
}): JSX.Element {
  return (
    <div role="alertdialog" aria-label="Confirm Overwrite">
      <p>{prompt}</p>
      <button type="button" onClick={onConfirm}>
        Overwrite
      </button>
      <button type="button" onClick={onDecline}>
        Do not overwrite
      </button>
    </div>
  );
}

/**
 * The banner area, progress, result line, and overwrite confirmation of the view.
 *
 * @param props The component properties.
 * @returns The rendered panel.
 */
export function ProgressPanel({
  state,
  onCancel,
  onConfirmOverwrite,
  onDeclineOverwrite,
}: ProgressPanelProps): JSX.Element {
  const statusText = describeStatus(state.status);
  const active = state.phase === "running" || state.phase === "cancelling";
  return (
    <section aria-label="Conversion result">
      {statusText === null ? null : <p>{statusText}</p>}
      {state.errorText === null ? null : <p role="alert">{state.errorText}</p>}
      {state.warnings.length === 0 ? null : (
        <ul aria-label="Parse warnings">
          {state.warnings.map((warning, index) => (
            <li key={`${String(index)}:${warning}`}>{warning}</li>
          ))}
        </ul>
      )}
      {state.phase === "starting" ? <p>Starting...</p> : null}
      {active ? <RunningArea state={state} onCancel={onCancel} /> : null}
      {state.phase === "succeeded" ? <p>{successLine(state)}</p> : null}
      {state.phase === "cancelled" ? <p>{CANCELLED_TEXT}</p> : null}
      {state.phase === "confirming_overwrite" &&
      state.overwritePrompt !== null ? (
        <OverwritePrompt
          prompt={state.overwritePrompt}
          onConfirm={onConfirmOverwrite}
          onDecline={onDeclineOverwrite}
        />
      ) : null}
    </section>
  );
}
