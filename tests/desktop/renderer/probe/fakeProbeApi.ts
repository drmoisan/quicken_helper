import type {
  ProbeApi,
  ProbeDialogOptions,
  ProbeFinishedNotification,
  ProbeInvokeOutcome,
  ProbeNotification,
  ProbeProgressNotification,
  ProbeServiceStatus,
} from "../../../../desktop/renderer/probe/probeApi";
import type { ProbeRunFinishedResult } from "../../../../desktop/shared/protocol/v1-grocery";

// A fake Probe port and synthetic notifications for the Probe view tests. Every path and
// report text is synthetic.

/** A fake port with manual notification and status emitters; every call is recorded. */
export class FakeProbeApi implements ProbeApi {
  status: ProbeServiceStatus = "ready";
  readonly notificationListeners = new Set<
    (notification: ProbeNotification) => void
  >();
  readonly statusListeners = new Set<(status: ProbeServiceStatus) => void>();
  readonly invoke = jest.fn<
    Promise<ProbeInvokeOutcome>,
    ["probe.run" | "task.cancel", unknown]
  >(() => Promise.resolve({ ok: true, result: { task_id: "t1" } }));
  readonly selectInputFile = jest.fn<
    Promise<string | null>,
    [ProbeDialogOptions]
  >(() => Promise.resolve(null));
  readonly selectOutputFile = jest.fn<
    Promise<string | null>,
    [ProbeDialogOptions]
  >(() => Promise.resolve(null));
  readonly getStatus = jest.fn<Promise<ProbeServiceStatus>, []>(() =>
    Promise.resolve(this.status),
  );

  readonly onNotification = (
    listener: (notification: ProbeNotification) => void,
  ): (() => void) => {
    this.notificationListeners.add(listener);
    return () => {
      this.notificationListeners.delete(listener);
    };
  };

  readonly onStatusChange = (
    listener: (status: ProbeServiceStatus) => void,
  ): (() => void) => {
    this.statusListeners.add(listener);
    return () => {
      this.statusListeners.delete(listener);
    };
  };

  /** Deliver a notification to every registered listener. */
  emit(notification: ProbeNotification): void {
    for (const listener of [...this.notificationListeners]) {
      listener(notification);
    }
  }

  /** Deliver a status to every registered listener. */
  emitStatus(status: ProbeServiceStatus): void {
    for (const listener of [...this.statusListeners]) {
      listener(status);
    }
  }

  /** The `[method, params]` pairs of the `probe.run` calls. */
  runCalls(): unknown[] {
    return this.invoke.mock.calls
      .filter(([method]) => method === "probe.run")
      .map(([, params]) => params);
  }
}

/** A synthetic report text with two lines. */
export const REPORT_TEXT = "# QDX Probe (synthetic)\nentries: 2";

/** A finished result of a run with no output path. */
export const RESULT_WITHOUT_OUTPUT: ProbeRunFinishedResult = {
  report_text: REPORT_TEXT,
  report_path: null,
  artifacts_dir: null,
  artifacts: [],
};

/** A finished result of a run that wrote the report and two artifacts. */
export const RESULT_WITH_ARTIFACTS: ProbeRunFinishedResult = {
  report_text: REPORT_TEXT,
  report_path: "C:\\out\\report.txt",
  artifacts_dir: "C:\\out",
  artifacts: ["C:\\out\\a.bin", "C:\\out\\b.bin"],
};

/** A `task.progress` notification. */
export const progress = (
  taskId: string,
  fraction: number | null,
  message: string,
): ProbeProgressNotification => ({
  kind: "progress",
  taskId,
  fraction,
  message,
});

/** A successful `task.finished` notification. */
export const succeeded = (
  taskId: string,
  result: unknown,
): ProbeFinishedNotification => ({
  kind: "finished",
  taskId,
  outcome: "succeeded",
  result,
});
