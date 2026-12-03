import type { ConvertError } from "./convertTypes";

/** The sidecar status as the view sees it. */
export type ConvertServiceStatus = "starting" | "ready" | "fatal";

/** A notification delivered to the view. */
export type ConvertNotification =
  | {
      readonly kind: "progress";
      readonly taskId: string;
      readonly fraction: number | null;
      readonly message: string;
    }
  | {
      readonly kind: "finished";
      readonly taskId: string;
      readonly outcome: "succeeded" | "failed" | "cancelled";
      readonly result?: Readonly<Record<string, unknown>>;
      readonly error?: ConvertError;
    };

/** The outcome of an invoked method: a result or an error, never a throw. */
export type ConvertInvokeOutcome =
  | { readonly ok: true; readonly result: unknown }
  | { readonly ok: false; readonly error: ConvertError };

/** The extension and file-type filters of a file dialog. */
export interface ConvertDialogOptions {
  readonly title: string;
  readonly defaultExtension?: string;
  readonly filters: readonly {
    readonly name: string;
    readonly extensions: readonly string[];
  }[];
}

/** The narrow interface through which the view reaches the sidecar and the dialogs. */
export interface ConvertApi {
  invoke(
    method: "convert.run" | "task.cancel",
    params: unknown,
  ): Promise<ConvertInvokeOutcome>;
  onNotification(
    listener: (notification: ConvertNotification) => void,
  ): () => void;
  selectInputFile(options: ConvertDialogOptions): Promise<string | null>;
  selectOutputFile(options: ConvertDialogOptions): Promise<string | null>;
  getStatus(): Promise<ConvertServiceStatus>;
  onStatusChange(listener: (status: ConvertServiceStatus) => void): () => void;
}
