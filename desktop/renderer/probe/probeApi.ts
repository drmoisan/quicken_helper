/** The sidecar status as the Probe view sees it. */
export type ProbeServiceStatus = "starting" | "ready" | "fatal";

/** An error of a request or of a failed task. */
export interface ProbeError {
  readonly code: number;
  readonly message: string;
  readonly data?: unknown;
}

/** A `task.progress` notification as the view receives it. */
export interface ProbeProgressNotification {
  readonly kind: "progress";
  readonly taskId: string;
  readonly fraction: number | null;
  readonly message: string;
}

/** A `task.finished` notification as the view receives it. */
export interface ProbeFinishedNotification {
  readonly kind: "finished";
  readonly taskId: string;
  readonly outcome: "succeeded" | "failed" | "cancelled";
  /** The unvalidated result of a succeeded task. */
  readonly result?: unknown;
  /** The error of a failed or cancelled task. */
  readonly error?: ProbeError;
}

/** A notification delivered to the view. */
export type ProbeNotification =
  ProbeProgressNotification | ProbeFinishedNotification;

/** The outcome of an invoked method: a result or an error, never a rejection. */
export type ProbeInvokeOutcome =
  | { readonly ok: true; readonly result: unknown }
  | { readonly ok: false; readonly error: ProbeError };

/** The title and file-type filters of a file dialog. */
export interface ProbeDialogOptions {
  readonly title: string;
  readonly filters: readonly {
    readonly name: string;
    readonly extensions: readonly string[];
  }[];
}

/** The narrow interface through which the Probe view reaches the sidecar and the dialogs. */
export interface ProbeApi {
  readonly invoke: (
    method: "probe.run" | "task.cancel",
    params: unknown,
  ) => Promise<ProbeInvokeOutcome>;
  readonly onNotification: (
    listener: (notification: ProbeNotification) => void,
  ) => () => void;
  /** Ask for one existing file; null when the dialog is dismissed. */
  readonly selectInputFile: (
    options: ProbeDialogOptions,
  ) => Promise<string | null>;
  /** Ask for a file to write; null when the dialog is dismissed. */
  readonly selectOutputFile: (
    options: ProbeDialogOptions,
  ) => Promise<string | null>;
  readonly getStatus: () => Promise<ProbeServiceStatus>;
  readonly onStatusChange: (
    listener: (status: ProbeServiceStatus) => void,
  ) => () => void;
}
