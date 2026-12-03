import { act, fireEvent, render, screen } from "@testing-library/react";

import type {
  ConvertApi,
  ConvertDialogOptions,
  ConvertInvokeOutcome,
  ConvertNotification,
  ConvertServiceStatus,
} from "../../../desktop/renderer/convert/convertApi";
import { ConvertView } from "../../../desktop/renderer/convert/ConvertView";

type InvokeMethod = "convert.run" | "task.cancel";

/** A fake interface with manual notification and status emitters; every call is recorded. */
export class FakeConvertApi implements ConvertApi {
  status: ConvertServiceStatus = "ready";
  readonly notificationListeners = new Set<
    (notification: ConvertNotification) => void
  >();
  readonly statusListeners = new Set<(status: ConvertServiceStatus) => void>();
  readonly invoke = jest.fn<
    Promise<ConvertInvokeOutcome>,
    [InvokeMethod, unknown]
  >(() => Promise.resolve({ ok: true, result: { task_id: "t1" } }));
  readonly selectInputFile = jest.fn<
    Promise<string | null>,
    [ConvertDialogOptions]
  >(() => Promise.resolve(null));
  readonly selectOutputFile = jest.fn<
    Promise<string | null>,
    [ConvertDialogOptions]
  >(() => Promise.resolve(null));
  readonly getStatus = jest.fn<Promise<ConvertServiceStatus>, []>(() =>
    Promise.resolve(this.status),
  );

  readonly onNotification = (
    listener: (notification: ConvertNotification) => void,
  ): (() => void) => {
    this.notificationListeners.add(listener);
    return () => {
      this.notificationListeners.delete(listener);
    };
  };

  readonly onStatusChange = (
    listener: (status: ConvertServiceStatus) => void,
  ): (() => void) => {
    this.statusListeners.add(listener);
    return () => {
      this.statusListeners.delete(listener);
    };
  };

  emit(notification: ConvertNotification): void {
    for (const listener of [...this.notificationListeners]) {
      listener(notification);
    }
  }

  emitStatus(status: ConvertServiceStatus): void {
    for (const listener of [...this.statusListeners]) {
      listener(status);
    }
  }

  /** The params of the nth `convert.run` call. */
  convertParams(call = 0): unknown {
    const calls = this.invoke.mock.calls.filter(
      ([method]) => method === "convert.run",
    );
    return calls.at(call)?.[1];
  }

  /** Make the next invoke answer with an error response. */
  failNext(code: number, message: string, data?: unknown): void {
    this.invoke.mockResolvedValueOnce({
      ok: false,
      error: data === undefined ? { code, message } : { code, message, data },
    });
  }
}

/** A `task.progress` notification. */
export const progress = (
  taskId: string,
  fraction: number | null,
  message: string,
): ConvertNotification => ({ kind: "progress", taskId, fraction, message });

/** A successful `task.finished` notification. */
export const succeeded = (
  taskId: string,
  result: Readonly<Record<string, unknown>> = {},
): ConvertNotification => ({
  kind: "finished",
  taskId,
  outcome: "succeeded",
  result,
});

/** Let pending promise chains settle inside `act`. */
export async function settle(): Promise<void> {
  await act(async () => {
    await Promise.resolve();
  });
}

/** Render the view over `api` and let the first status read settle. */
export async function renderView(api: ConvertApi): Promise<void> {
  render(<ConvertView api={api} />);
  await settle();
}

/** Type `value` into the field with the accessible `label`. */
export function type(label: string, value: string): void {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

/** Click the button named `name` and let pending promise chains settle. */
export async function click(name: string): Promise<void> {
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name }));
    await Promise.resolve();
  });
}

/** Fill both paths and click Run. */
export async function fillAndRun(
  input = "C:\\data\\in.qif",
  output = "C:\\data\\out.csv",
): Promise<void> {
  type("Input file", input);
  type("Output file", output);
  await click("Run Conversion");
}

/** Deliver a notification through the fake and let pending promise chains settle. */
export async function emit(
  api: FakeConvertApi,
  notification: ConvertNotification,
): Promise<void> {
  await act(async () => {
    api.emit(notification);
    await Promise.resolve();
  });
}

/** Deliver a status through the fake and let pending promise chains settle. */
export async function emitStatus(
  api: FakeConvertApi,
  status: ConvertServiceStatus,
): Promise<void> {
  await act(async () => {
    api.emitStatus(status);
    await Promise.resolve();
  });
}

/** The text of the log pane. */
export const logText = (): string => screen.getByRole("log").textContent;
