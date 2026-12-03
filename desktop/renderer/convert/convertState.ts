import type { ConvertNotification, ConvertServiceStatus } from "./convertApi";
import {
  CANCELLED_TEXT,
  describeError,
  FATAL_TEXT,
  type ErrorPresentation,
} from "./convertErrors";
import { deriveOutputPath, validateForm } from "./convertParams";
import {
  DEFAULT_FORM,
  type ConvertForm,
  type ConvertResult,
} from "./convertTypes";

/** The states of the conversion state machine. */
export type ConvertPhase =
  | "idle"
  | "starting"
  | "running"
  | "cancelling"
  | "confirming_overwrite"
  | "succeeded"
  | "failed"
  | "cancelled";

/** A field validation error shown beside the form. */
export interface FieldError {
  readonly field: "input_path" | "output_path";
  readonly message: string;
}

/** The whole state of the Convert view. */
export interface ConvertState {
  readonly form: ConvertForm;
  readonly status: ConvertServiceStatus;
  readonly phase: ConvertPhase;
  /** Incremented per request to start; the view starts one request per value. */
  readonly requestId: number;
  /** True when the request of `requestId` carries a confirmed overwrite. */
  readonly overwrite: boolean;
  /** The form as submitted; the log and the status line read it. */
  readonly submitted: ConvertForm | null;
  readonly taskId: string | null;
  readonly fraction: number | null;
  readonly message: string;
  readonly progressLines: readonly string[];
  readonly buffered: readonly ConvertNotification[];
  readonly result: ConvertResult | null;
  readonly warnings: readonly string[];
  readonly errorText: string | null;
  readonly fieldError: FieldError | null;
  readonly overwritePrompt: string | null;
}

/** The actions of the reducer. */
export type ConvertAction =
  | {
      readonly type: "edit";
      readonly patch: Partial<Omit<ConvertForm, "outputFromDialog">>;
      readonly fromDialog?: boolean;
    }
  | { readonly type: "submit" }
  | { readonly type: "started"; readonly taskId: string }
  | {
      readonly type: "progress";
      readonly notification: Extract<ConvertNotification, { kind: "progress" }>;
    }
  | {
      readonly type: "finished";
      readonly notification: Extract<ConvertNotification, { kind: "finished" }>;
    }
  | { readonly type: "cancel_requested" }
  | { readonly type: "overwrite_requested"; readonly prompt: string }
  | { readonly type: "overwrite_confirmed" }
  | { readonly type: "overwrite_declined" }
  | {
      readonly type: "request_failed";
      readonly presentation: ErrorPresentation;
    }
  | { readonly type: "status_changed"; readonly status: ConvertServiceStatus };

/** The state before any user action. */
export const INITIAL_STATE: ConvertState = {
  form: DEFAULT_FORM,
  status: "ready",
  phase: "idle",
  requestId: 0,
  overwrite: false,
  submitted: null,
  taskId: null,
  fraction: null,
  message: "",
  progressLines: [],
  buffered: [],
  result: null,
  warnings: [],
  errorText: null,
  fieldError: null,
  overwritePrompt: null,
};

/** Return true when the phase has a task or a request in flight. */
export function isActive(phase: ConvertPhase): boolean {
  return (
    phase === "starting" ||
    phase === "running" ||
    phase === "cancelling" ||
    phase === "confirming_overwrite"
  );
}

/** Apply a form edit; a format change derives the output path, a path edit sets the dialog flag. */
function applyEdit(
  state: ConvertState,
  patch: Partial<Omit<ConvertForm, "outputFromDialog">>,
  fromDialog: boolean,
): ConvertState {
  if (isActive(state.phase)) {
    return state;
  }
  let form: ConvertForm = { ...state.form, ...patch };
  if ("outputPath" in patch) {
    form = { ...form, outputFromDialog: fromDialog };
  }
  if (
    patch.outputFormat !== undefined &&
    patch.outputFormat !== state.form.outputFormat
  ) {
    const derived = deriveOutputPath(
      form.inputPath,
      form.outputPath,
      form.outputFormat,
    );
    // A derived path replaces the text, so it is no longer the dialog's confirmed choice.
    form =
      derived === form.outputPath
        ? form
        : { ...form, outputPath: derived, outputFromDialog: false };
  }
  // A field error and its banner describe the previous values, so an edit clears them.
  return {
    ...state,
    form,
    fieldError: null,
    errorText: state.fieldError === null ? state.errorText : null,
  };
}

/** Return the state with the cleared per-run fields, ready for a new request. */
function beginRun(state: ConvertState, overwrite: boolean): ConvertState {
  return {
    ...state,
    phase: "starting",
    requestId: state.requestId + 1,
    overwrite,
    taskId: null,
    fraction: null,
    message: "",
    buffered: [],
    overwritePrompt: null,
    fieldError: null,
  };
}

/** Handle `submit`: validate, clear the previous run, and start a request. */
function applySubmit(state: ConvertState): ConvertState {
  if (isActive(state.phase) || state.status !== "ready") {
    return state;
  }
  const invalid = validateForm(state.form);
  if (invalid !== null) {
    return { ...state, fieldError: invalid, errorText: invalid.message };
  }
  return {
    ...beginRun(state, false),
    submitted: state.form,
    progressLines: [],
    result: null,
    warnings: [],
    errorText: null,
  };
}

/** Apply a progress notification of the active task. */
function applyProgress(
  state: ConvertState,
  note: Extract<ConvertNotification, { kind: "progress" }>,
): ConvertState {
  if (state.phase === "starting") {
    return { ...state, buffered: [...state.buffered, note] };
  }
  if (
    (state.phase !== "running" && state.phase !== "cancelling") ||
    note.taskId !== state.taskId
  ) {
    return state;
  }
  return {
    ...state,
    fraction: note.fraction,
    message: note.message,
    progressLines:
      note.message === ""
        ? state.progressLines
        : [...state.progressLines, note.message],
  };
}

/** Apply a finished notification of the active task. */
function applyFinished(
  state: ConvertState,
  note: Extract<ConvertNotification, { kind: "finished" }>,
): ConvertState {
  if (state.phase === "starting") {
    return { ...state, buffered: [...state.buffered, note] };
  }
  if (
    (state.phase !== "running" && state.phase !== "cancelling") ||
    note.taskId !== state.taskId
  ) {
    return state;
  }
  if (note.outcome === "succeeded") {
    // A cancel that arrives during the final write still ends as success.
    const result: ConvertResult = note.result ?? {};
    return {
      ...state,
      phase: "succeeded",
      result,
      warnings: result.stats?.errors ?? [],
      errorText: null,
      taskId: null,
    };
  }
  const presentation = describeError(note.error, "finished");
  if (note.outcome === "cancelled" || presentation.outcome === "cancelled") {
    return { ...state, phase: "cancelled", errorText: null, taskId: null };
  }
  return {
    ...state,
    phase: "failed",
    errorText: presentation.text,
    taskId: null,
  };
}

/** Handle `started`: enter `running` and replay the buffered notifications of the task. */
function applyStarted(state: ConvertState, taskId: string): ConvertState {
  if (state.phase !== "starting") {
    return state;
  }
  let next: ConvertState = {
    ...state,
    phase: "running",
    taskId,
    buffered: [],
  };
  // Replay in arrival order; notifications of another task are dropped.
  for (const note of state.buffered) {
    if (note.taskId !== taskId) {
      continue;
    }
    next =
      note.kind === "progress"
        ? applyProgress(next, note)
        : applyFinished(next, note);
  }
  return next;
}

/** Handle `request_failed`: a field error returns to idle; anything else fails the run. */
function applyRequestFailed(
  state: ConvertState,
  presentation: ErrorPresentation,
): ConvertState {
  if (state.phase !== "starting") {
    return state;
  }
  if (presentation.outcome === "ignored") {
    return { ...state, phase: "idle" };
  }
  if (presentation.outcome === "cancelled") {
    return { ...state, phase: "cancelled", errorText: null };
  }
  if (presentation.action === "show_input_field_error") {
    return {
      ...state,
      phase: "idle",
      errorText: presentation.text,
      fieldError: { field: "input_path", message: presentation.text },
    };
  }
  if (presentation.action === "show_output_field_error") {
    return {
      ...state,
      phase: "idle",
      errorText: presentation.text,
      fieldError: { field: "output_path", message: presentation.text },
    };
  }
  return { ...state, phase: "failed", errorText: presentation.text };
}

/** Handle `status_changed`: a fatal status ends an active task as failed. */
function applyStatus(
  state: ConvertState,
  status: ConvertServiceStatus,
): ConvertState {
  const next = { ...state, status };
  if (
    status === "fatal" &&
    (state.phase === "running" || state.phase === "cancelling")
  ) {
    return { ...next, phase: "failed", errorText: FATAL_TEXT, taskId: null };
  }
  return next;
}

/**
 * The reducer of the Convert view.
 *
 * @param state The current state.
 * @param action The action.
 * @returns The next state; the same object when the action does not apply.
 */
export function convertReducer(
  state: ConvertState,
  action: ConvertAction,
): ConvertState {
  switch (action.type) {
    case "edit":
      return applyEdit(state, action.patch, action.fromDialog === true);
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
    case "overwrite_requested":
      return state.phase === "starting"
        ? {
            ...state,
            phase: "confirming_overwrite",
            overwritePrompt: action.prompt,
          }
        : state;
    case "overwrite_confirmed":
      return state.phase === "confirming_overwrite"
        ? beginRun(state, true)
        : state;
    case "overwrite_declined":
      return state.phase === "confirming_overwrite"
        ? { ...state, phase: "idle", overwritePrompt: null }
        : state;
    case "request_failed":
      return applyRequestFailed(state, action.presentation);
    case "status_changed":
      return applyStatus(state, action.status);
  }
}

/** Return the writer line of a successful run, selected by the submitted form. */
function writerLine(form: ConvertForm, path: string): string {
  if (form.outputFormat === "qif") {
    return `Writing QIF → ${path}`;
  }
  if (form.csvProfile === "quicken-windows") {
    return `Writing CSV (Quicken Windows profile) → ${path}`;
  }
  if (form.csvProfile === "quicken-mac") {
    return `Writing CSV (Quicken Mac/Mint profile) → ${path}`;
  }
  return form.explodeSplits
    ? `Writing CSV (exploded splits) → ${path}`
    : `Writing CSV (flattened) → ${path}`;
}

/** Return the log lines that a successful result adds. */
function successLines(state: ConvertState, result: ConvertResult): string[] {
  const lines: string[] = [];
  const stats = result.stats;
  if (
    stats?.transactions_parsed !== undefined &&
    stats.lines_read !== undefined &&
    stats.transactions_skipped !== undefined
  ) {
    lines.push(
      `Parsed ${String(stats.transactions_parsed)} transactions (lines=${String(stats.lines_read)}, skipped=${String(stats.transactions_skipped)}).`,
    );
  }
  if (state.warnings.length > 0) {
    lines.push(
      "Parse warnings:",
      ...state.warnings.map((warning) => `- ${warning}`),
    );
  }
  if (result.transactions_written !== undefined) {
    lines.push(
      `Transactions after filters: ${String(result.transactions_written)}`,
    );
  }
  if (state.submitted !== null) {
    lines.push(writerLine(state.submitted, outputPathOf(state)));
  }
  return lines;
}

/** Return the output path of a finished run: the result's, else the submitted one. */
export function outputPathOf(state: ConvertState): string {
  return state.result?.output_path ?? state.submitted?.outputPath.trim() ?? "";
}

/**
 * Build the log from the state; it is rebuilt per render and cleared at submit.
 *
 * @param state The view state.
 * @returns The log lines, in order.
 */
export function buildLog(state: ConvertState): string[] {
  const lines = [...state.progressLines];
  if (state.phase === "succeeded" && state.result !== null) {
    lines.push(...successLines(state, state.result));
  }
  if (state.phase === "cancelled") {
    lines.push(CANCELLED_TEXT);
  }
  if (state.phase === "failed" && state.errorText !== null) {
    lines.push(`ERROR: ${state.errorText}`);
  }
  return lines;
}
