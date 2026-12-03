import { isJsonObject } from "../../shared/protocol/json-rpc";
import { ErrorCode, type TaskError } from "../../shared/protocol/v1-methods";

/** How an alert is presented: fatal disables every action. */
export type AlertSeverity = "fatal" | "error" | "warning" | "info";

/** The presentation of one D4 error. */
export interface DescribedError {
  readonly severity: AlertSeverity;
  readonly text: string;
}

/** Context of a D4 error that selects its text. */
export interface DescribeErrorOptions {
  /** The view that issued the request; selects the -32002 text. */
  readonly scope?: "transactions" | "categories";
  /** True when the request was `task.cancel`; -32005 is then ignored. */
  readonly cancelling?: boolean;
}

/**
 * Return the presentation of a D4 error code (spec `### Error handling (D4)`).
 *
 * @param code The D4 error code.
 * @param message The message to show for codes whose text carries it.
 * @param options The scope and cancel context.
 * @returns The severity and text, or null when the error is ignored.
 */
export function describeError(
  code: number,
  message: string,
  options: DescribeErrorOptions = {},
): DescribedError | null {
  switch (code) {
    case ErrorCode.parseError:
    case ErrorCode.invalidRequest:
    case ErrorCode.methodNotFound:
    case ErrorCode.internalError:
      return {
        severity: "error",
        text: `Internal error (code ${String(code)}): ${message}`,
      };
    case ErrorCode.invalidParams:
    case ErrorCode.ioError:
    case ErrorCode.inputParseError:
      return { severity: "error", text: message };
    case ErrorCode.protocolVersionMismatch:
      return {
        severity: "fatal",
        text: `Protocol version mismatch: ${message}. Every action is disabled.`,
      };
    case ErrorCode.invalidState:
      return {
        severity: "error",
        text:
          options.scope === "categories"
            ? "Run transaction matching first."
            : "No session loaded. Click 'Load' first.",
      };
    case ErrorCode.taskNotFound:
      return options.cancelling === true
        ? null
        : { severity: "error", text: message };
    case ErrorCode.taskCancelled:
      return { severity: "info", text: "Cancelled." };
    case ErrorCode.busy:
      return { severity: "warning", text: "Another operation is running." };
    default:
      return {
        severity: "error",
        text: `Error (code ${String(code)}): ${message}`,
      };
  }
}

/**
 * Return the message of a sidecar error, followed by its `data.detail` text when present.
 * The protocol fixes `message` to the code name, so the detail carries the specifics.
 *
 * @param error The error object.
 * @returns The message text.
 */
export function errorMessageText(error: TaskError): string {
  const detail: unknown = isJsonObject(error.data)
    ? error.data.detail
    : undefined;
  return typeof detail === "string"
    ? `${error.message}: ${detail}`
    : error.message;
}

/**
 * Describe a sidecar error object.
 *
 * @param error The error object.
 * @param options The scope and cancel context.
 * @returns The severity and text, or null when the error is ignored.
 */
export function describeTaskError(
  error: TaskError,
  options: DescribeErrorOptions = {},
): DescribedError | null {
  return describeError(error.code, errorMessageText(error), options);
}
