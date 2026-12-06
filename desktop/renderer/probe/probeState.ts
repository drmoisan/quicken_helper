import type { ProbeRunFinishedResult } from "../../shared/protocol/v1-grocery";
import type {
  ProbeError,
  ProbeFinishedNotification,
  ProbeNotification,
  ProbeProgressNotification,
  ProbeServiceStatus,
} from "./probeApi";
import { EMPTY_FORM, readProbeResult, type ProbeForm } from "./probeParams";

/** User-facing text for a blank QDX field. */
export const QDX_REQUIRED_TEXT = "Enter the path of a QDX file.";
/** User-facing text for a busy sidecar. */
export const BUSY_TEXT =
  "Another operation is running. Try again when it finishes.";
/** User-facing text for a probe that could not be started. */
export const COULD_NOT_START_TEXT = "The probe could not be started.";
/** User-facing text for a task that failed without a message. */
export const FAILED_TEXT = "The probe failed.";
/** User-facing text for a cancelled probe. */
export const CANCELLED_TEXT = "Probe cancelled.";
/** User-facing text for a finished result the view cannot read. */
export const MALFORMED_TEXT =
  "The probe returned a result that cannot be read.";
/** User-facing text for the `starting` status. */
export const STARTING_TEXT = "Waiting for the probe service...";
/** User-facing text for the `fatal` status. */
export const FATAL_TEXT =
  "The probe service is not available. Restart the application.";

const CODE_IO_ERROR = -32003;
const CODE_BUSY = -32007;

/** The states of the probe state machine. */
export type ProbePhase =
  | "idle"
  | "starting"
  | "running"
  | "cancelling"
  | "succeeded"
  | "failed"
  | "cancelled";

/** The whole state of the Probe view. */
export interface ProbeState {
  readonly form: ProbeForm;
  readonly status: ProbeServiceStatus;
  readonly phase: ProbePhase;
  readonly taskId: string | null;
  readonly fraction: number | null;
  readonly message: string;
  /** Notifications that arrived before the `probe.run` response named the task. */
  readonly buffered: readonly ProbeNotification[];
  readonly result: ProbeRunFinishedResult | null;
  readonly errorText: string | null;
}

/** The actions of the reducer. */
export type ProbeAction =
  | { readonly type: "edit"; readonly patch: Partial<ProbeForm> }
  | { readonly type: "submit" }
  | { readonly type: "started"; readonly taskId: string }
  | {
      readonly type: "progress";
      readonly notification: ProbeProgressNotification;
    }
  | {
      readonly type: "finished";
      readonly notification: ProbeFinishedNotification;
    }
  | { readonly type: "cancel_requested" }
  | {
      readonly type: "request_failed";
      readonly error: ProbeError | null;
      readonly qdxPath: string;
    }
  | { readonly type: "status_changed"; readonly status: ProbeServiceStatus };

/** The state before any user action. */
export const INITIAL_STATE: ProbeState = {
  form: EMPTY_FORM,
  status: "starting",
  phase: "idle",
  taskId: null,
  fraction: null,
  message: "",
  buffered: [],
  result: null,
  errorText: null,
};

/** Return true when the phase has a request or a task in flight. */
export function isActive(phase: ProbePhase): boolean {
  return phase === "starting" || phase === "running" || phase === "cancelling";
}

/** Return true when the phase has a started task that has not finished. */
function hasTask(phase: ProbePhase): boolean {
  return phase === "running" || phase === "cancelling";
}

/** Return the `path` of a `not_found` error, or null for any other error data. */
function notFoundPath(data: unknown, qdxPath: string): string | null {
  if (typeof data !== "object" || data === null) {
    return null;
  }
  if (Reflect.get(data, "reason") !== "not_found") {
    return null;
  }
  const path: unknown = Reflect.get(data, "path");
  return typeof path === "string" ? path : qdxPath;
}

/**
 * Describe the error that answered a `probe.run` request.
 *
 * @param error The error, or null when the response carried neither a task nor an error.
 * @param qdxPath The submitted QDX path, named when the error data has no path.
 * @returns The inline message. A missing QDX file is named as the probe CLI names it.
 */
export function describeRequestError(
  error: ProbeError | null,
  qdxPath: string,
): string {
  if (error === null) {
    return COULD_NOT_START_TEXT;
  }
  if (error.code === CODE_BUSY) {
    return BUSY_TEXT;
  }
  const missing =
    error.code === CODE_IO_ERROR ? notFoundPath(error.data, qdxPath) : null;
  if (missing !== null) {
    return `QDX not found: ${missing}`;
  }
  return error.message === "" ? COULD_NOT_START_TEXT : error.message;
}

/** Handle `submit`: require a QDX path, clear the previous run, and enter `starting`. */
function applySubmit(state: ProbeState): ProbeState {
  if (isActive(state.phase) || state.status !== "ready") {
    return state;
  }
  if (state.form.qdxPath.trim() === "") {
    return { ...state, errorText: QDX_REQUIRED_TEXT };
  }
  return {
    ...state,
    phase: "starting",
    taskId: null,
    fraction: null,
    message: "",
    buffered: [],
    result: null,
    errorText: null,
  };
}

/** Apply a progress notification of the active task. */
function applyProgress(
  state: ProbeState,
  note: ProbeProgressNotification,
): ProbeState {
  if (state.phase === "starting") {
    return { ...state, buffered: [...state.buffered, note] };
  }
  if (!hasTask(state.phase) || note.taskId !== state.taskId) {
    return state;
  }
  return { ...state, fraction: note.fraction, message: note.message };
}

/** Apply a finished notification of the active task. */
function applyFinished(
  state: ProbeState,
  note: ProbeFinishedNotification,
): ProbeState {
  if (state.phase === "starting") {
    return { ...state, buffered: [...state.buffered, note] };
  }
  if (!hasTask(state.phase) || note.taskId !== state.taskId) {
    return state;
  }
  if (note.outcome === "cancelled") {
    return { ...state, phase: "cancelled", taskId: null };
  }
  if (note.outcome === "failed") {
    const message = note.error?.message ?? "";
    return {
      ...state,
      phase: "failed",
      taskId: null,
      errorText: message === "" ? FAILED_TEXT : message,
    };
  }
  // A cancel that arrives after the probe has started still ends as success.
  const result = readProbeResult(note.result);
  return result === null
    ? { ...state, phase: "failed", taskId: null, errorText: MALFORMED_TEXT }
    : { ...state, phase: "succeeded", taskId: null, result };
}

/** Handle `started`: enter `running` and replay the buffered notifications of the task. */
function applyStarted(state: ProbeState, taskId: string): ProbeState {
  if (state.phase !== "starting") {
    return state;
  }
  let next: ProbeState = { ...state, phase: "running", taskId, buffered: [] };
  // Replay in arrival order; a notification of another task changes nothing.
  for (const note of state.buffered) {
    next =
      note.kind === "progress"
        ? applyProgress(next, note)
        : applyFinished(next, note);
  }
  return next;
}

/** Handle `status_changed`: a fatal status ends a started task as failed. */
function applyStatus(
  state: ProbeState,
  status: ProbeServiceStatus,
): ProbeState {
  return status === "fatal" && hasTask(state.phase)
    ? { ...state, status, phase: "failed", taskId: null, errorText: FATAL_TEXT }
    : { ...state, status };
}

/**
 * The reducer of the Probe view.
 *
 * @param state The current state.
 * @param action The action.
 * @returns The next state; the same object when the action does not apply.
 */
export function probeReducer(
  state: ProbeState,
  action: ProbeAction,
): ProbeState {
  switch (action.type) {
    case "edit":
      // The form is fixed while a request or a task is in flight.
      return isActive(state.phase)
        ? state
        : { ...state, form: { ...state.form, ...action.patch } };
    case "submit":
      return applySubmit(state);
    case "started":
      return applyStarted(state, action.taskId);
    case "progress":
      return applyProgress(state, action.notification);
    case "finished":
      return applyFinished(state, action.notification);
    case "cancel_requested":
      return state.phase === "running"
        ? { ...state, phase: "cancelling" }
        : state;
    case "request_failed":
      // A request that was not accepted returns to idle, so no progress is displayed.
      return state.phase === "starting"
        ? {
            ...state,
            phase: "idle",
            errorText: describeRequestError(action.error, action.qdxPath),
          }
        : state;
    case "status_changed":
      return applyStatus(state, action.status);
  }
}

/**
 * Return the user-facing text of a sidecar status that blocks the form.
 *
 * @param status The service status.
 * @returns The text, or null when the status is `ready`.
 */
export function describeStatus(status: ProbeServiceStatus): string | null {
  if (status === "starting") {
    return STARTING_TEXT;
  }
  return status === "fatal" ? FATAL_TEXT : null;
}
