import type { NotificationMap } from "../protocol/v1-methods";
import type {
  RetailerSyncCommand,
  RetailerSyncStatus,
} from "../retailer-sync/sync-command";
import type { RendererMethod } from "./channels";

/** The error part of a failed InvokeOutcome; codes are D4 codes. */
export interface InvokeError {
  readonly code: number;
  readonly message: string;
  readonly data?: unknown;
}

/**
 * The result envelope of every renderer-to-main call. Handlers resolve to it and never
 * throw, because Electron passes only `message` for a thrown handler error (decision 1).
 */
export type InvokeOutcome<T> =
  | { readonly ok: true; readonly result: T }
  | { readonly ok: false; readonly error: InvokeError };

/** Why the lifecycle is restarting the sidecar. */
export type RestartReason =
  | "spawn_error"
  | "handshake_timeout"
  | "handshake_failed"
  | "process_exit"
  | "ping_timeout";

/** Why the lifecycle stopped supervising the sidecar. */
export type FatalReason =
  | "sidecar_not_packaged"
  | "python_not_resolved"
  | "protocol_version_mismatch"
  | "restart_limit_reached";

/** The serializable projection of the sidecar lifecycle state, discriminated on `state`. */
export type SidecarStatus =
  | { readonly state: "stopped" }
  | { readonly state: "stopping" }
  | { readonly state: "starting"; readonly attempt: number }
  | { readonly state: "handshaking"; readonly attempt: number }
  | {
      readonly state: "ready";
      readonly protocolVersion: string;
      readonly sidecarVersion: string;
    }
  | { readonly state: "degraded"; readonly missedPings: number }
  | {
      readonly state: "restarting";
      readonly attempt: number;
      readonly reason: RestartReason;
    }
  | {
      readonly state: "fatal";
      readonly reason: FatalReason;
      readonly detail: string;
    };

/** A protocol notification as the renderer receives it. */
export type ProtocolNotification = {
  [K in keyof NotificationMap]: {
    readonly method: K;
    readonly params: NotificationMap[K];
  };
}[keyof NotificationMap];

/** A file-type filter of a file dialog. */
export interface FileFilter {
  readonly name: string;
  readonly extensions: readonly string[];
}

/** Options of `openFile`. */
export interface OpenFileOptions {
  readonly title?: string;
  readonly defaultPath?: string;
  readonly filters?: readonly FileFilter[];
  readonly multiple?: boolean;
}

/** Options of `saveFile`. */
export interface SaveFileOptions {
  readonly title?: string;
  readonly defaultPath?: string;
  readonly filters?: readonly FileFilter[];
}

/** The single object the preload exposes as `window.quickenHelper` (D7). */
export interface QuickenHelperApi {
  invoke(
    method: RendererMethod,
    params: unknown,
  ): Promise<InvokeOutcome<unknown>>;
  onNotification(
    listener: (notification: ProtocolNotification) => void,
  ): () => void;
  onStatus(listener: (status: SidecarStatus) => void): () => void;
  getStatus(): Promise<SidecarStatus>;
  openFile(options: OpenFileOptions): Promise<string[] | null>;
  saveFile(options: SaveFileOptions): Promise<string | null>;
  /** Send a retailer sync command; resolves to the retailer's status after the command. */
  retailerSync(
    command: RetailerSyncCommand,
  ): Promise<InvokeOutcome<RetailerSyncStatus>>;
  /** Listen for retailer sync status changes; the returned function unsubscribes. */
  onRetailerSyncStatus(
    listener: (status: RetailerSyncStatus) => void,
  ): () => void;
}
