import type {
  FatalReason,
  RestartReason,
  SidecarStatus,
} from "../shared/ipc/bridge-api";
import { isJsonObject } from "../shared/protocol/json-rpc";
import { ErrorCode, PROTOCOL_VERSION } from "../shared/protocol/v1-methods";
import { JsonRpcClient } from "./json-rpc-client";
import {
  isSupportedProtocol,
  type LifecycleState,
  planRestart,
  projectStatus,
  readHandshake,
  type ReadyState,
} from "./lifecycle-status";
import { NdjsonFramer } from "./ndjson-framer";
import type {
  ChildProcessLike,
  Logger,
  SidecarCommandResolution,
  SpawnProcess,
  TimerHandle,
  Timers,
} from "./ports";

/** Timing and limit settings of the lifecycle (spec `LifecycleConfig` defaults). */
export interface LifecycleConfig {
  readonly handshakeTimeoutMs: number;
  readonly pingIntervalMs: number;
  readonly pingTimeoutMs: number;
  readonly maxMissedPings: number;
  readonly maxRestartAttempts: number;
  /** Backoff before restart attempt `attempt` (1-based). */
  readonly restartBackoffMs: (attempt: number) => number;
  readonly shutdownKillTimeoutMs: number;
  readonly requestTimeoutMs: number;
}

/** The default lifecycle settings; the reason for each value is stated in the spec. */
export const DEFAULT_LIFECYCLE_CONFIG: LifecycleConfig = {
  handshakeTimeoutMs: 15000,
  pingIntervalMs: 10000,
  pingTimeoutMs: 5000,
  maxMissedPings: 2,
  maxRestartAttempts: 3,
  restartBackoffMs: (attempt) => 1000 * attempt,
  shutdownKillTimeoutMs: 3000,
  requestTimeoutMs: 30000,
};

/** The client name sent in `system.handshake`. */
export const CLIENT_NAME = "quicken-helper-desktop";

/** Collaborators of a SidecarLifecycle. */
export interface SidecarLifecycleDeps {
  readonly resolveCommand: () => SidecarCommandResolution;
  readonly spawn: SpawnProcess;
  readonly timers: Timers;
  readonly logger: Logger;
  /** Receives the projected status on every transition. */
  readonly onStatus: (status: SidecarStatus) => void;
  readonly config?: Partial<LifecycleConfig>;
}

/**
 * Start, handshake, supervise, restart, and stop the Python sidecar (epic decision D8).
 *
 * The lifecycle spawns the sidecar through the injected spawner, frames its standard
 * output into the JSON-RPC client, forwards standard error lines to the logger only,
 * checks the handshake protocol major version, pings the sidecar, restarts it at most
 * `maxRestartAttempts` consecutive times, and shuts it down with a kill timeout. Every
 * transition publishes a SidecarStatus through `onStatus`. All timing uses the injected
 * Timers, so tests drive it with a fake scheduler.
 */
export class SidecarLifecycle {
  /** The JSON-RPC client of the current sidecar process; ids increase across restarts. */
  readonly client: JsonRpcClient;
  private readonly deps: SidecarLifecycleDeps;
  private readonly config: LifecycleConfig;
  private state: LifecycleState = { kind: "stopped" };
  private child: ChildProcessLike | undefined;
  private session: ReadyState | undefined;
  private restartCount = 0;
  private missedPings = 0;
  private pingTimer: TimerHandle | undefined;
  private backoffTimer: TimerHandle | undefined;
  private killTimer: TimerHandle | undefined;
  private stopPromise: Promise<void> | undefined;
  private resolveStop: (() => void) | undefined;

  /**
   * @param deps The command resolver, spawner, timers, logger, status callback, and
   * optional configuration overrides.
   */
  constructor(deps: SidecarLifecycleDeps) {
    this.deps = deps;
    this.config = { ...DEFAULT_LIFECYCLE_CONFIG, ...deps.config };
    this.client = new JsonRpcClient({
      write: (line) => {
        this.writeLine(line);
      },
      timers: deps.timers,
      logger: deps.logger,
    });
  }

  /** The current status projection. */
  getStatus(): SidecarStatus {
    return projectStatus(this.state);
  }

  /** Start the sidecar from `stopped`; any other state is left unchanged. */
  start(): void {
    if (this.state.kind !== "stopped") {
      return;
    }
    this.restartCount = 0;
    this.launch(1);
  }

  /**
   * Stop the sidecar from any state and resolve once it is `stopped`.
   *
   * A running sidecar receives `system.shutdown` and end of input, and is killed when it
   * has not exited after `shutdownKillTimeoutMs`. A second call while stopping returns the
   * same promise and sends nothing.
   *
   * @returns A promise that resolves when the state is `stopped`.
   */
  stop(): Promise<void> {
    if (this.stopPromise !== undefined) {
      return this.stopPromise;
    }
    // Route by state: no process (stopped, restarting, starting) stops at once, a fatal
    // state kills any remaining process, and a running process is shut down gracefully.
    // `stopping` without a pending stop promise does not occur; it resolves at once.
    switch (this.state.kind) {
      case "stopped":
      case "stopping":
        return Promise.resolve();
      case "fatal":
        this.cancelTimers();
        this.child?.kill();
        this.detach();
        this.transition({ kind: "stopped" });
        return Promise.resolve();
      case "starting":
      case "restarting":
        this.cancelTimers();
        this.transition({ kind: "stopping" });
        this.transition({ kind: "stopped" });
        return Promise.resolve();
      case "handshaking":
      case "ready":
      case "degraded":
        return this.shutDownRunning();
    }
  }

  /** Send `system.shutdown`, end input, and wait for exit or the kill timeout. */
  private shutDownRunning(): Promise<void> {
    this.cancelTimers();
    this.transition({ kind: "stopping" });
    this.stopPromise = new Promise((resolve) => {
      this.resolveStop = resolve;
    });
    this.sendShutdown();
    this.killTimer = this.deps.timers.schedule(() => {
      this.deps.logger.warn("Killing the sidecar after the shutdown timeout.");
      this.child?.kill();
      this.finishStop();
    }, this.config.shutdownKillTimeoutMs);
    return this.stopPromise;
  }

  /** Enter `stopped` after a graceful or forced shutdown. */
  private finishStop(): void {
    this.cancelTimers();
    this.detach();
    this.transition({ kind: "stopped" });
    const resolve = this.resolveStop;
    this.resolveStop = undefined;
    this.stopPromise = undefined;
    resolve?.();
  }

  /** Resolve the command, spawn the sidecar, and begin the handshake. */
  private launch(attempt: number): void {
    this.transition({ kind: "starting", attempt });
    // A status listener may have called stop() during the transition; do not spawn then.
    if (this.state.kind !== "starting") {
      return;
    }
    const resolution = this.deps.resolveCommand();
    if (!resolution.ok) {
      this.enterFatal(resolution.error, resolution.detail);
      return;
    }
    let child: ChildProcessLike;
    try {
      child = this.deps.spawn(
        resolution.command,
        resolution.args,
        resolution.options,
      );
    } catch (error) {
      this.handleFailure("spawn_error", describeError(error));
      return;
    }
    this.attach(child);
    this.transition({ kind: "handshaking", attempt });
    void this.handshake(child);
  }

  /** Wire the streams and events of a newly spawned child. */
  private attach(child: ChildProcessLike): void {
    this.child = child;
    const stdoutFramer = new NdjsonFramer({
      onLine: (line) => {
        if (child === this.child) {
          this.client.handleLine(line);
        }
      },
      logger: this.deps.logger,
    });
    const stderrFramer = new NdjsonFramer({
      onLine: (line) => {
        this.deps.logger.info("Sidecar standard error.", { line });
      },
      logger: this.deps.logger,
    });
    child.stdout.setEncoding("utf8");
    child.stdout.on("data", (chunk) => {
      stdoutFramer.push(chunk);
    });
    child.stderr.setEncoding("utf8");
    child.stderr.on("data", (chunk) => {
      stderrFramer.push(chunk);
    });
    child.stdin.on("error", (error) => {
      this.deps.logger.warn("Sidecar standard input failed.", {
        detail: error.message,
      });
    });
    child.on("exit", (code, signal) => {
      this.onChildGone(
        child,
        "process_exit",
        `code ${String(code)}, signal ${String(signal)}`,
      );
    });
    child.on("error", (error) => {
      this.onChildGone(child, "spawn_error", error.message);
    });
  }

  /** Send the handshake and act on its outcome unless the state moved on meanwhile. */
  private async handshake(child: ChildProcessLike): Promise<void> {
    const outcome = await this.client.request(
      "system.handshake",
      { protocol_version: PROTOCOL_VERSION, client_name: CLIENT_NAME },
      { timeoutMs: this.config.handshakeTimeoutMs },
    );
    if (child !== this.child || this.state.kind !== "handshaking") {
      return;
    }
    // Success with major 1 is ready, another major or -32001 is fatal, a timeout or any
    // other error restarts. An exit is handled by the exit event, which detaches first.
    if (outcome.ok) {
      const ready = readHandshake(outcome.result);
      if (ready === undefined) {
        this.handleFailure("handshake_failed", "Malformed handshake result.");
      } else if (isSupportedProtocol(ready.protocolVersion)) {
        this.enterReady(ready);
      } else {
        this.refuseVersion(`Sidecar protocol ${ready.protocolVersion}.`);
      }
    } else if (outcome.error.code === ErrorCode.protocolVersionMismatch) {
      this.refuseVersion(outcome.error.message);
    } else if (reasonOf(outcome.error.data) === "request_timeout") {
      this.handleFailure("handshake_timeout", "No handshake response.");
    } else {
      this.handleFailure("handshake_failed", outcome.error.message);
    }
  }

  /** Enter fatal for a protocol mismatch, shut the sidecar down, and kill it on timeout. */
  private refuseVersion(detail: string): void {
    this.enterFatal("protocol_version_mismatch", detail);
    this.sendShutdown();
    this.killTimer = this.deps.timers.schedule(() => {
      this.child?.kill();
      this.detach();
    }, this.config.shutdownKillTimeoutMs);
  }

  /** Enter ready and schedule the first health ping. */
  private enterReady(ready: ReadyState): void {
    this.session = ready;
    this.missedPings = 0;
    this.transition(ready);
    this.schedulePing();
  }

  private schedulePing(): void {
    this.pingTimer = this.deps.timers.schedule(() => {
      void this.ping();
    }, this.config.pingIntervalMs);
  }

  /** Send one health ping and update ready, degraded, or restart on its outcome. */
  private async ping(): Promise<void> {
    const child = this.child;
    const outcome = await this.client.request(
      "system.ping",
      {},
      { timeoutMs: this.config.pingTimeoutMs },
    );
    const supervised =
      this.state.kind === "ready" || this.state.kind === "degraded";
    if (child !== this.child || !supervised) {
      return;
    }
    // An ok ping resets the restart counter and leaves degraded; a missed ping degrades,
    // and the configured number of consecutive misses restarts the sidecar.
    if (outcome.ok) {
      this.restartCount = 0;
      this.missedPings = 0;
      if (this.state.kind === "degraded" && this.session !== undefined) {
        this.transition(this.session);
      }
      this.schedulePing();
      return;
    }
    this.missedPings += 1;
    if (this.missedPings >= this.config.maxMissedPings) {
      this.handleFailure("ping_timeout", "Consecutive health pings missed.");
      return;
    }
    this.transition({ kind: "degraded", missedPings: this.missedPings });
    this.schedulePing();
  }

  /** React to an exit or error event of `child`, ignoring a child already replaced. */
  private onChildGone(
    child: ChildProcessLike,
    reason: RestartReason,
    detail: string,
  ): void {
    if (child !== this.child) {
      return;
    }
    // While stopping the exit completes the stop; in fatal the process is only released;
    // in a running state the unexpected exit restarts the sidecar.
    switch (this.state.kind) {
      case "stopping":
        this.finishStop();
        return;
      case "fatal":
        this.killTimer?.cancel();
        this.detach();
        return;
      default:
        this.detach();
        this.handleFailure(reason, detail);
    }
  }

  /** Kill any current process and restart after the backoff, or enter fatal at the limit. */
  private handleFailure(reason: RestartReason, detail: string): void {
    this.cancelTimers();
    if (this.child !== undefined) {
      this.child.kill();
      this.detach();
    }
    const decision = planRestart(
      this.restartCount,
      this.config.maxRestartAttempts,
      this.config.restartBackoffMs,
    );
    if (decision.kind === "limit_reached") {
      this.enterFatal(
        "restart_limit_reached",
        `Last failure: ${reason}. ${detail}`,
      );
      return;
    }
    // The restarting status carries restart number n; the next launch is attempt n + 1.
    const attempt = decision.restartCount;
    this.restartCount = attempt;
    this.transition({ kind: "restarting", attempt, reason });
    this.backoffTimer = this.deps.timers.schedule(() => {
      this.launch(attempt + 1);
    }, decision.backoffMs);
  }

  private enterFatal(reason: FatalReason, detail: string): void {
    this.cancelTimers();
    this.transition({ kind: "fatal", reason, detail });
  }

  /** Send `system.shutdown` and end standard input of the current process. */
  private sendShutdown(): void {
    void this.client.request(
      "system.shutdown",
      {},
      { timeoutMs: this.config.shutdownKillTimeoutMs },
    );
    this.child?.stdin.end();
  }

  /** Forget the current process and resolve its pending requests with sidecar_exited. */
  private detach(): void {
    this.child = undefined;
    this.client.rejectAll("sidecar_exited");
  }

  private cancelTimers(): void {
    this.pingTimer?.cancel();
    this.backoffTimer?.cancel();
    this.killTimer?.cancel();
    this.pingTimer = undefined;
    this.backoffTimer = undefined;
    this.killTimer = undefined;
  }

  /** Write one line to the current process, failing when none is running. */
  private writeLine(line: string): void {
    if (this.child === undefined) {
      throw new Error("The sidecar is not running.");
    }
    this.child.stdin.write(line);
  }

  /** Record a transition, log it, and publish the new status. */
  private transition(next: LifecycleState): void {
    const from = this.state.kind;
    this.state = next;
    this.deps.logger.info("Sidecar state changed.", { from, to: next.kind });
    if (next.kind === "restarting") {
      this.deps.logger.warn("Restarting the sidecar.", {
        attempt: next.attempt,
        reason: next.reason,
      });
    } else if (next.kind === "fatal") {
      this.deps.logger.error("The sidecar entered a fatal state.", {
        reason: next.reason,
        detail: next.detail,
      });
    }
    this.deps.onStatus(projectStatus(next));
  }
}

/** Return `data.reason` of an error outcome when it is a string. */
function reasonOf(data: unknown): string | undefined {
  return isJsonObject(data) && typeof data.reason === "string"
    ? data.reason
    : undefined;
}

/** Return the message of a thrown value. */
function describeError(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}
