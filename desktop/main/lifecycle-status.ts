/**
 * Pure parts of the sidecar lifecycle: the internal state union, its projection to the
 * serializable SidecarStatus, the handshake result reader, and the restart-counter policy.
 * Split from sidecar-lifecycle.ts by the plan's file-size contingency.
 */
import type {
  FatalReason,
  RestartReason,
  SidecarStatus,
} from "../shared/ipc/bridge-api";
import { isJsonObject } from "../shared/protocol/json-rpc";

/** Internal lifecycle state, discriminated on `kind`. */
export type LifecycleState =
  | { readonly kind: "stopped" }
  | { readonly kind: "starting"; readonly attempt: number }
  | { readonly kind: "handshaking"; readonly attempt: number }
  | {
      readonly kind: "ready";
      readonly protocolVersion: string;
      readonly sidecarVersion: string;
      readonly methods: readonly string[];
    }
  | { readonly kind: "degraded"; readonly missedPings: number }
  | {
      readonly kind: "restarting";
      readonly attempt: number;
      readonly reason: RestartReason;
    }
  | {
      readonly kind: "fatal";
      readonly reason: FatalReason;
      readonly detail: string;
    }
  | { readonly kind: "stopping" };

/** The ready state, which also records the handshake result. */
export type ReadyState = Extract<LifecycleState, { kind: "ready" }>;

/**
 * Project an internal lifecycle state to the serializable SidecarStatus.
 *
 * @param state The internal state.
 * @returns The status the renderer sees; `ready` carries no method list.
 */
export function projectStatus(state: LifecycleState): SidecarStatus {
  switch (state.kind) {
    case "stopped":
    case "stopping":
      return { state: state.kind };
    case "starting":
    case "handshaking":
      return { state: state.kind, attempt: state.attempt };
    case "ready":
      return {
        state: "ready",
        protocolVersion: state.protocolVersion,
        sidecarVersion: state.sidecarVersion,
      };
    case "degraded":
      return { state: "degraded", missedPings: state.missedPings };
    case "restarting":
      return {
        state: "restarting",
        attempt: state.attempt,
        reason: state.reason,
      };
    case "fatal":
      return { state: "fatal", reason: state.reason, detail: state.detail };
  }
}

/**
 * Read a handshake result into a ready state, or return undefined when it is malformed.
 *
 * @param result The `result` of the handshake response.
 * @returns The ready state carrying the sidecar's versions and methods.
 */
export function readHandshake(result: unknown): ReadyState | undefined {
  if (
    !isJsonObject(result) ||
    typeof result.protocol_version !== "string" ||
    typeof result.sidecar_version !== "string"
  ) {
    return undefined;
  }
  const methods = Array.isArray(result.methods)
    ? result.methods.filter((name): name is string => typeof name === "string")
    : [];
  return {
    kind: "ready",
    protocolVersion: result.protocol_version,
    sidecarVersion: result.sidecar_version,
    methods,
  };
}

/**
 * Return true when `protocolVersion` has major version 1, the only major the shell accepts.
 *
 * @param protocolVersion The `major.minor` version the sidecar reported.
 * @returns Whether the version is compatible.
 */
export function isSupportedProtocol(protocolVersion: string): boolean {
  return protocolVersion.split(".")[0] === "1";
}

/** The decision after a failure: restart after a backoff, or stop at the limit. */
export type RestartDecision =
  | {
      readonly kind: "restart";
      readonly restartCount: number;
      readonly backoffMs: number;
    }
  | { readonly kind: "limit_reached" };

/**
 * Apply the restart counter rule: at most `maxRestartAttempts` consecutive restarts.
 *
 * @param restartCount The consecutive restarts made so far (reset by the first ok ping).
 * @param maxRestartAttempts The configured limit.
 * @param restartBackoffMs The backoff of a 1-based restart attempt.
 * @returns The next restart count and its backoff, or `limit_reached`.
 */
export function planRestart(
  restartCount: number,
  maxRestartAttempts: number,
  restartBackoffMs: (attempt: number) => number,
): RestartDecision {
  if (restartCount >= maxRestartAttempts) {
    return { kind: "limit_reached" };
  }
  const next = restartCount + 1;
  return {
    kind: "restart",
    restartCount: next,
    backoffMs: restartBackoffMs(next),
  };
}
