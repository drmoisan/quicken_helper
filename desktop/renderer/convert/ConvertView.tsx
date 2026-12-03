import { useEffect, useReducer, type JSX } from "react";

import type { ConvertApi } from "./convertApi";
import { ConvertFormFields, type FormPatch } from "./ConvertForm";
import { describeError } from "./convertErrors";
import {
  buildConvertParams,
  INPUT_DIALOG_OPTIONS,
  outputDialogOptions,
  validateForm,
} from "./convertParams";
import {
  buildLog,
  convertReducer,
  INITIAL_STATE,
  isActive,
  type ConvertAction,
  type ConvertState,
} from "./convertState";
import { LogPane } from "./LogPane";
import { ProgressPanel } from "./ProgressPanel";

/** Properties of the Convert view. */
export interface ConvertViewProps {
  /** The narrow interface to the sidecar and the file dialogs. */
  readonly api: ConvertApi;
}

/** Return the task id of a `convert.run` result, or null when it has none. */
function readTaskId(result: unknown): string | null {
  if (typeof result !== "object" || result === null) {
    return null;
  }
  const taskId: unknown = Reflect.get(result, "task_id");
  return typeof taskId === "string" ? taskId : null;
}

/** Dispatch the outcome of a `convert.run` request: started, overwrite prompt, or failure. */
async function startRequest(
  api: ConvertApi,
  dispatch: (action: ConvertAction) => void,
  state: ConvertState,
  overwrite: boolean,
): Promise<void> {
  const params = buildConvertParams(state.form, overwrite);
  try {
    const outcome = await api.invoke("convert.run", params);
    const taskId = outcome.ok ? readTaskId(outcome.result) : null;
    if (taskId !== null) {
      dispatch({ type: "started", taskId });
      return;
    }
    const error = outcome.ok ? null : outcome.error;
    const presentation = describeError(error, "response", params.output_path);
    // An existing output asks for confirmation; every other error fails the request.
    dispatch(
      presentation.action === "confirm_overwrite"
        ? { type: "overwrite_requested", prompt: presentation.text }
        : { type: "request_failed", presentation },
    );
  } catch (error: unknown) {
    // A rejected invoke is a transport failure and gets the generic presentation.
    const message = error instanceof Error ? error.message : "";
    dispatch({
      type: "request_failed",
      presentation: describeError({ code: -32603, message }, "response"),
    });
  }
}

/** Subscribe to notifications and status; the notifications are subscribed before any invoke. */
function useConvertApiEvents(
  api: ConvertApi,
  dispatch: (action: ConvertAction) => void,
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

/**
 * The Convert view: the Tk Convert form with progress, cancellation, and result display.
 * It reaches the sidecar only through `api`.
 *
 * @param props The component properties.
 * @returns The rendered view.
 */
export function ConvertView({ api }: ConvertViewProps): JSX.Element {
  const [state, dispatch] = useReducer(convertReducer, {
    ...INITIAL_STATE,
    status: "starting",
  });
  useConvertApiEvents(api, dispatch);

  const active = isActive(state.phase);
  const disabled = active || state.status === "fatal";

  const onRun = (): void => {
    // The Run button is disabled while active or not ready; the reducer shows a field
    // error for an invalid form, and the request is sent only for a valid one.
    dispatch({ type: "submit" });
    if (validateForm(state.form) === null) {
      void startRequest(api, dispatch, state, false);
    }
  };
  const onConfirmOverwrite = (): void => {
    dispatch({ type: "overwrite_confirmed" });
    void startRequest(api, dispatch, state, true);
  };
  const onCancel = (): void => {
    dispatch({ type: "cancel_requested" });
    // A rejected cancel and a -32005 answer change nothing; task.finished decides the state.
    void api
      .invoke("task.cancel", { task_id: state.taskId })
      .then(undefined, () => undefined);
  };
  const onEdit = (patch: FormPatch): void => {
    dispatch({ type: "edit", patch });
  };
  const onBrowseInput = (): void => {
    void api.selectInputFile(INPUT_DIALOG_OPTIONS).then((path) => {
      if (path !== null) {
        dispatch({ type: "edit", patch: { inputPath: path } });
      }
      return undefined;
    });
  };
  const onBrowseOutput = (): void => {
    void api
      .selectOutputFile(outputDialogOptions(state.form.outputFormat))
      .then((path) => {
        if (path !== null) {
          dispatch({
            type: "edit",
            patch: { outputPath: path },
            fromDialog: true,
          });
        }
        return undefined;
      });
  };

  return (
    <section aria-label="Convert">
      <h2>Convert</h2>
      <ConvertFormFields
        form={state.form}
        disabled={disabled}
        invalidField={state.fieldError?.field ?? null}
        onEdit={onEdit}
        onBrowseInput={onBrowseInput}
        onBrowseOutput={onBrowseOutput}
      />
      <button
        type="button"
        disabled={active || state.status !== "ready"}
        onClick={onRun}
      >
        Run Conversion
      </button>
      <ProgressPanel
        state={state}
        onCancel={onCancel}
        onConfirmOverwrite={onConfirmOverwrite}
        onDeclineOverwrite={() => {
          dispatch({ type: "overwrite_declined" });
        }}
      />
      <LogPane lines={buildLog(state)} />
    </section>
  );
}
