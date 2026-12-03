/** A JSON-RPC 2.0 request or response identifier. */
export type JsonRpcId = string | number;

/** A JSON-RPC 2.0 request, which expects a response with the same `id`. */
export interface JsonRpcRequest<P = unknown> {
  readonly jsonrpc: "2.0";
  readonly id: JsonRpcId;
  readonly method: string;
  readonly params?: P;
}

/** A JSON-RPC 2.0 error object (D4 error codes). */
export interface JsonRpcErrorObject {
  readonly code: number;
  readonly message: string;
  readonly data?: unknown;
}

/** A successful JSON-RPC 2.0 response. */
export interface JsonRpcSuccess<R = unknown> {
  readonly jsonrpc: "2.0";
  readonly id: JsonRpcId;
  readonly result: R;
}

/** A failed JSON-RPC 2.0 response; `id` is null when the request could not be read. */
export interface JsonRpcFailure {
  readonly jsonrpc: "2.0";
  readonly id: JsonRpcId | null;
  readonly error: JsonRpcErrorObject;
}

/** Either kind of JSON-RPC 2.0 response. */
export type JsonRpcResponse<R = unknown> = JsonRpcSuccess<R> | JsonRpcFailure;

/** A JSON-RPC 2.0 notification: a message with a method and no `id`. */
export interface JsonRpcNotification<P = unknown> {
  readonly jsonrpc: "2.0";
  readonly method: string;
  readonly params: P;
}

/**
 * Return true when `value` is a non-null object that is not an array.
 *
 * @param value The value to test.
 * @returns Whether the value is a plain JSON object.
 */
export function isJsonObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/**
 * Return true when `value` is a JSON-RPC error object with a numeric code and a string message.
 *
 * @param value The value to test.
 * @returns Whether the value is an error object.
 */
function isErrorObject(value: unknown): value is JsonRpcErrorObject {
  return (
    isJsonObject(value) &&
    typeof value.code === "number" &&
    typeof value.message === "string"
  );
}

/**
 * Return true when `value` is a JSON-RPC 2.0 success or failure response.
 *
 * @param value The parsed message.
 * @returns Whether the message is a response.
 */
export function isResponse(value: unknown): value is JsonRpcResponse {
  if (!isJsonObject(value) || value.jsonrpc !== "2.0" || !("id" in value)) {
    return false;
  }
  const id = value.id;
  const validId =
    typeof id === "string" || typeof id === "number" || id === null;
  if (!validId) {
    return false;
  }
  // A success carries `result`; a failure carries a well-formed `error` object.
  return "result" in value || isErrorObject(value.error);
}

/**
 * Return true when `value` is a JSON-RPC 2.0 notification: a string method and no `id`.
 *
 * @param value The parsed message.
 * @returns Whether the message is a notification.
 */
export function isNotification(value: unknown): value is JsonRpcNotification {
  return (
    isJsonObject(value) &&
    value.jsonrpc === "2.0" &&
    !("id" in value) &&
    typeof value.method === "string"
  );
}
