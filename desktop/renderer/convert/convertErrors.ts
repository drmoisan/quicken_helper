import { INPUT_PATH_MESSAGE, OUTPUT_PATH_MESSAGE } from "./convertParams";
import type { ConvertServiceStatus } from "./convertApi";

/** User-facing text for a conversion that could not be started. */
export const COULD_NOT_START_TEXT = "The conversion could not be started.";
/** User-facing text for a busy sidecar. */
export const BUSY_TEXT =
  "Another operation is running. Try again when it finishes.";
/** User-facing text for a cancelled conversion. */
export const CANCELLED_TEXT = "Conversion cancelled.";
/** User-facing text for a task that failed without a message. */
export const FAILED_TEXT = "The conversion failed.";
/** User-facing text for the `starting` status. */
export const STARTING_TEXT = "Waiting for the conversion service...";
/** User-facing text for the `fatal` status. */
export const FATAL_TEXT =
  "The conversion service is not available. Restart the application.";

/** Where an error arrived: a response to a request, or the error of a failed task. */
export type ErrorArrival = "response" | "finished";

/** What the view does besides showing the text. */
export type ErrorAction =
  | "none"
  | "confirm_overwrite"
  | "show_input_field_error"
  | "show_output_field_error";

/** The presentation of an error. `ignored` means the error changes nothing. */
export interface ErrorPresentation {
  readonly text: string;
  readonly action: ErrorAction;
  readonly outcome: "error" | "cancelled" | "ignored";
}

const CODE_INVALID_PARAMS = -32602;
const CODE_INVALID_STATE = -32002;
const CODE_IO_ERROR = -32003;
const CODE_TASK_NOT_FOUND = -32005;
const CODE_TASK_CANCELLED = -32006;
const CODE_BUSY = -32007;

/** Return a string member of `data`, or undefined when `data` has no such string. */
function dataString(data: unknown, key: string): string | undefined {
  if (typeof data !== "object" || data === null) {
    return undefined;
  }
  const value: unknown = Reflect.get(data, key);
  return typeof value === "string" && value !== "" ? value : undefined;
}

/** Return the numeric `code` and string `message` of an error value, or null when malformed. */
function readError(
  error: unknown,
): { code: number; message: string; data: unknown } | null {
  if (typeof error !== "object" || error === null) {
    return null;
  }
  const code: unknown = Reflect.get(error, "code");
  const message: unknown = Reflect.get(error, "message");
  if (typeof code !== "number") {
    return null;
  }
  return {
    code,
    message: typeof message === "string" ? message : "",
    data: Reflect.get(error, "data"),
  };
}

/** Return the text, prefixed with ` ` when it is not empty. */
function spaced(text: string): string {
  return text === "" ? "" : ` ${text}`;
}

/** Return true when the `-32003` error of a response means the output already exists. */
function isOutputExists(message: string, data: unknown): boolean {
  const reason = dataString(data, "reason") ?? "";
  return (
    reason === "exists" ||
    reason.includes("output_exists") ||
    message.includes("output_exists")
  );
}

function describeResponseError(
  code: number,
  message: string,
  data: unknown,
  submittedOutputPath: string,
): ErrorPresentation {
  if (code === CODE_INVALID_PARAMS) {
    const field = dataString(data, "field") ?? dataString(data, "param");
    if (field === "input_path") {
      return {
        text: INPUT_PATH_MESSAGE,
        action: "show_input_field_error",
        outcome: "error",
      };
    }
    if (field === "output_path") {
      return {
        text: OUTPUT_PATH_MESSAGE,
        action: "show_output_field_error",
        outcome: "error",
      };
    }
    return {
      text: message || COULD_NOT_START_TEXT,
      action: "none",
      outcome: "error",
    };
  }
  if (code === CODE_BUSY) {
    return { text: BUSY_TEXT, action: "none", outcome: "error" };
  }
  if (code === CODE_IO_ERROR && isOutputExists(message, data)) {
    const path = dataString(data, "path") ?? submittedOutputPath;
    return {
      text: `The file already exists: ${path}. Do you want to overwrite it?`,
      action: "confirm_overwrite",
      outcome: "error",
    };
  }
  if (code === CODE_INVALID_STATE || code === CODE_IO_ERROR) {
    return {
      text: message || COULD_NOT_START_TEXT,
      action: "none",
      outcome: "error",
    };
  }
  if (code === CODE_TASK_CANCELLED) {
    return { text: CANCELLED_TEXT, action: "none", outcome: "cancelled" };
  }
  if (code === CODE_TASK_NOT_FOUND) {
    return { text: "", action: "none", outcome: "ignored" };
  }
  return {
    text: `${COULD_NOT_START_TEXT}${spaced(message)}`,
    action: "none",
    outcome: "error",
  };
}

function describeFinishedError(
  code: number,
  message: string,
  data: unknown,
): ErrorPresentation {
  if (code === CODE_TASK_CANCELLED) {
    return { text: CANCELLED_TEXT, action: "none", outcome: "cancelled" };
  }
  const detail = dataString(data, "detail") ?? message;
  const step = dataString(data, "step");
  const shown = detail === "" ? FAILED_TEXT : detail;
  return {
    text:
      step === undefined
        ? shown
        : `Conversion failed at step ${step}: ${shown}`,
    action: "none",
    outcome: "error",
  };
}

/**
 * Describe an error for the user, by the arrival point and the error code.
 *
 * @param error The error value; a malformed value gets the generic presentation.
 * @param arrival Whether the error answered a request or ended a task.
 * @param submittedOutputPath The output path of the request, used by the overwrite prompt.
 * @returns The text, the extra action, and the outcome class. Never throws.
 */
export function describeError(
  error: unknown,
  arrival: ErrorArrival,
  submittedOutputPath = "",
): ErrorPresentation {
  const parsed = readError(error);
  if (parsed === null) {
    return {
      text: arrival === "response" ? COULD_NOT_START_TEXT : FAILED_TEXT,
      action: "none",
      outcome: "error",
    };
  }
  return arrival === "response"
    ? describeResponseError(
        parsed.code,
        parsed.message,
        parsed.data,
        submittedOutputPath,
      )
    : describeFinishedError(parsed.code, parsed.message, parsed.data);
}

/**
 * Return the user-facing text of a sidecar status that blocks the form.
 *
 * @param status The service status.
 * @returns The text, or null when the status is `ready`.
 */
export function describeStatus(status: ConvertServiceStatus): string | null {
  if (status === "starting") {
    return STARTING_TEXT;
  }
  return status === "fatal" ? FATAL_TEXT : null;
}
