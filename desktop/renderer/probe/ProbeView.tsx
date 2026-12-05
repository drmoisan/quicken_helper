import { useEffect, useReducer, type JSX } from "react";

import type { ProbeApi, ProbeDialogOptions } from "./probeApi";
import {
  buildProbeParams,
  QDX_DIALOG_OPTIONS,
  QIF_DIALOG_OPTIONS,
  REPORT_DIALOG_OPTIONS,
  summaryLines,
  type ProbeForm,
} from "./probeParams";
import {
  CANCELLED_TEXT,
  describeStatus,
  INITIAL_STATE,
  isActive,
  probeReducer,
  type ProbeAction,
  type ProbeState,
} from "./probeState";

/** Properties of the Probe view. */
export interface ProbeViewProps {
  /** The narrow interface to the sidecar and the file dialogs. */
  readonly api: ProbeApi;
}

/** Return the task id of a `probe.run` result, or null when it has none. */
function readTaskId(result: unknown): string | null {
  if (typeof result !== "object" || result === null) {
    return null;
  }
  const taskId: unknown = Reflect.get(result, "task_id");
  return typeof taskId === "string" ? taskId : null;
}

/** Send `probe.run` for the form and dispatch `started` or `request_failed`. */
async function startRequest(
  api: ProbeApi,
  dispatch: (action: ProbeAction) => void,
  form: ProbeForm,
): Promise<void> {
  const params = buildProbeParams(form);
  const outcome = await api.invoke("probe.run", params);
  const taskId = outcome.ok ? readTaskId(outcome.result) : null;
  dispatch(
    taskId === null
      ? {
          type: "request_failed",
          error: outcome.ok ? null : outcome.error,
          qdxPath: params.qdx_path,
        }
      : { type: "started", taskId },
  );
}

/** Subscribe to notifications and status; the notifications are subscribed before any invoke. */
function useProbeApiEvents(
  api: ProbeApi,
  dispatch: (action: ProbeAction) => void,
): void {
  useEffect(() => {
    const stopNotifications = api.onNotification((notification) => {
      dispatch(
        notification.kind === "progress"
          ? { type: "progress", notification }
          : { type: "finished", notification },
      );
    });
    const stopStatus = api.onStatusChange((status) => {
      dispatch({ type: "status_changed", status });
    });
    let disposed = false;
    void api.getStatus().then((status) => {
      if (!disposed) {
        dispatch({ type: "status_changed", status });
      }
      return undefined;
    });
    return () => {
      disposed = true;
      stopNotifications();
      stopStatus();
    };
  }, [api, dispatch]);
}

/** Properties of one path field with its Browse button. */
interface PathFieldProps {
  readonly id: string;
  readonly label: string;
  readonly value: string;
  readonly disabled: boolean;
  readonly onChange: (value: string) => void;
  readonly onBrowse: () => void;
}

/**
 * A labelled path text field with a Browse button named after the field.
 *
 * @param props The component properties.
 * @returns The rendered field.
 */
function PathField({
  id,
  label,
  value,
  disabled,
  onChange,
  onBrowse,
}: PathFieldProps): JSX.Element {
  return (
    <div>
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        type="text"
        value={value}
        disabled={disabled}
        onChange={(event) => {
          onChange(event.target.value);
        }}
      />
      <button type="button" disabled={disabled} onClick={onBrowse}>
        {`Browse ${label}`}
      </button>
    </div>
  );
}

/**
 * The progress, error, report, and summary area of the view.
 *
 * @param props The view state and the cancel handler.
 * @returns The rendered area.
 */
function ProbeOutcome({
  state,
  onCancel,
}: {
  readonly state: ProbeState;
  readonly onCancel: () => void;
}): JSX.Element {
  const statusText = describeStatus(state.status);
  const running = state.phase === "running" || state.phase === "cancelling";
  return (
    <section aria-label="Probe result">
      {statusText === null ? null : <p>{statusText}</p>}
      {state.errorText === null ? null : <p role="alert">{state.errorText}</p>}
      {running ? (
        <div>
          {/* A null fraction renders an indeterminate bar: the value attribute is absent. */}
          <progress
            aria-label="Probe progress"
            {...(state.fraction === null
              ? {}
              : { value: state.fraction, max: 1 })}
          />
          <span>{state.message}</span>
          {state.phase === "cancelling" ? (
            <span>Cancelling...</span>
          ) : (
            <button type="button" onClick={onCancel}>
              Cancel Probe
            </button>
          )}
        </div>
      ) : null}
      {state.phase === "cancelled" ? <p>{CANCELLED_TEXT}</p> : null}
      {state.result === null ? null : (
        <>
          {/* One paragraph per summary line of the probe CLI. */}
          {summaryLines(state.result).map((line) => (
            <p key={line}>{line}</p>
          ))}
          <pre aria-label="Probe report">{state.result.report_text}</pre>
        </>
      )}
    </section>
  );
}

/**
 * The Probe view: the QDX probe of the command line, with three path fields, progress,
 * cancellation, the report text, and the summary lines. It reaches the sidecar only
 * through `api`.
 *
 * @param props The component properties.
 * @returns The rendered view.
 */
export function ProbeView({ api }: ProbeViewProps): JSX.Element {
  const [state, dispatch] = useReducer(probeReducer, INITIAL_STATE);
  useProbeApiEvents(api, dispatch);

  const active = isActive(state.phase);
  const disabled = active || state.status === "fatal";

  const onRun = (): void => {
    // The reducer shows an inline message for a blank QDX field; the request is sent
    // only when the field has a path.
    dispatch({ type: "submit" });
    if (state.form.qdxPath.trim() !== "") {
      void startRequest(api, dispatch, state.form);
    }
  };
  const onCancel = (): void => {
    dispatch({ type: "cancel_requested" });
    // The answer changes nothing; task.finished decides the state.
    void api.invoke("task.cancel", { task_id: state.taskId });
  };
  const edit = (patch: Partial<ProbeForm>): void => {
    dispatch({ type: "edit", patch });
  };
  /** Open a dialog and write a chosen path into the field that `toPatch` names. */
  const browse = (
    select: (options: ProbeDialogOptions) => Promise<string | null>,
    options: ProbeDialogOptions,
    toPatch: (path: string) => Partial<ProbeForm>,
  ): void => {
    void select(options).then((path) => {
      if (path !== null) {
        edit(toPatch(path));
      }
      return undefined;
    });
  };

  return (
    <section aria-label="QDX Probe">
      <h2>QDX Probe</h2>
      <PathField
        id="probe-qdx-path"
        label="QDX file"
        value={state.form.qdxPath}
        disabled={disabled}
        onChange={(qdxPath) => {
          edit({ qdxPath });
        }}
        onBrowse={() => {
          browse(api.selectInputFile, QDX_DIALOG_OPTIONS, (qdxPath) => ({
            qdxPath,
          }));
        }}
      />
      <PathField
        id="probe-data-model-path"
        label="Data-model QIF"
        value={state.form.dataModelPath}
        disabled={disabled}
        onChange={(dataModelPath) => {
          edit({ dataModelPath });
        }}
        onBrowse={() => {
          browse(api.selectInputFile, QIF_DIALOG_OPTIONS, (dataModelPath) => ({
            dataModelPath,
          }));
        }}
      />
      <PathField
        id="probe-out-path"
        label="Report output"
        value={state.form.outPath}
        disabled={disabled}
        onChange={(outPath) => {
          edit({ outPath });
        }}
        onBrowse={() => {
          browse(api.selectOutputFile, REPORT_DIALOG_OPTIONS, (outPath) => ({
            outPath,
          }));
        }}
      />
      <p>
        The data-model QIF and the report output are optional. Type a directory
        path in the report output field to write the report into that directory.
      </p>
      <button
        type="button"
        disabled={active || state.status !== "ready"}
        onClick={onRun}
      >
        Run Probe
      </button>
      <ProbeOutcome state={state} onCancel={onCancel} />
    </section>
  );
}
