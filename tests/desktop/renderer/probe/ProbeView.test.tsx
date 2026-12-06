/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";

import type {
  ProbeNotification,
  ProbeServiceStatus,
} from "../../../../desktop/renderer/probe/probeApi";
import {
  QDX_DIALOG_OPTIONS,
  QIF_DIALOG_OPTIONS,
  REPORT_DIALOG_OPTIONS,
} from "../../../../desktop/renderer/probe/probeParams";
import {
  CANCELLED_TEXT,
  FATAL_TEXT,
  QDX_REQUIRED_TEXT,
  STARTING_TEXT,
} from "../../../../desktop/renderer/probe/probeState";
import { ProbeView } from "../../../../desktop/renderer/probe/ProbeView";
import {
  FakeProbeApi,
  progress,
  REPORT_TEXT,
  RESULT_WITH_ARTIFACTS,
  RESULT_WITHOUT_OUTPUT,
  succeeded,
} from "./fakeProbeApi";

/** Let pending promise chains settle inside `act`. */
async function settle(): Promise<void> {
  await act(async () => {
    await Promise.resolve();
    await Promise.resolve();
  });
}

/** Render the view over `api` and let the first status read settle. */
async function renderView(api: FakeProbeApi): Promise<() => void> {
  const { unmount } = render(<ProbeView api={api} />);
  await settle();
  return unmount;
}

/** Type `value` into the field with the accessible `label`. */
function type(label: string, value: string): void {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

/** Click the button named `name` and let pending promise chains settle. */
async function click(name: string): Promise<void> {
  fireEvent.click(screen.getByRole("button", { name }));
  await settle();
}

/** Deliver a notification through the fake and let pending promise chains settle. */
async function emit(
  api: FakeProbeApi,
  notification: ProbeNotification,
): Promise<void> {
  act(() => {
    api.emit(notification);
  });
  await settle();
}

/** Deliver a status through the fake inside `act`. */
function emitStatus(api: FakeProbeApi, status: ProbeServiceStatus): void {
  act(() => {
    api.emitStatus(status);
  });
}

/** Type a QDX path and click Run Probe. */
async function runWithQdx(path = "C:\\data\\in.qdx"): Promise<void> {
  type("QDX file", path);
  await click("Run Probe");
}

// Component tests of the Probe view over a fake port with manual emitters.
describe("ProbeView", () => {
  afterEach(() => {
    cleanup();
    jest.resetAllMocks();
  });

  it("sends probe.run with the typed paths", async () => {
    // Arrange
    const api = new FakeProbeApi();
    await renderView(api);
    type("Data-model QIF", "C:\\data\\model.qif");
    type("Report output", "C:\\out\\report.txt");

    // Act
    await runWithQdx();

    // Assert
    expect(api.runCalls()).toEqual([
      {
        qdx_path: "C:\\data\\in.qdx",
        data_model_path: "C:\\data\\model.qif",
        out_path: "C:\\out\\report.txt",
      },
    ]);
  });

  it("fills the paths from openFile and saveFile with the qdx, qif, and txt filters", async () => {
    // Arrange
    const api = new FakeProbeApi();
    api.selectInputFile
      .mockResolvedValueOnce("C:\\picked\\in.qdx")
      .mockResolvedValueOnce("C:\\picked\\model.qif");
    api.selectOutputFile.mockResolvedValueOnce("C:\\picked\\report.txt");
    await renderView(api);

    // Act
    await click("Browse QDX file");
    await click("Browse Data-model QIF");
    await click("Browse Report output");

    // Assert
    expect(api.selectInputFile.mock.calls).toEqual([
      [QDX_DIALOG_OPTIONS],
      [QIF_DIALOG_OPTIONS],
    ]);
    expect(api.selectOutputFile.mock.calls).toEqual([[REPORT_DIALOG_OPTIONS]]);
    expect(screen.getByLabelText("QDX file")).toHaveValue("C:\\picked\\in.qdx");
    expect(screen.getByLabelText("Data-model QIF")).toHaveValue(
      "C:\\picked\\model.qif",
    );
    expect(screen.getByLabelText("Report output")).toHaveValue(
      "C:\\picked\\report.txt",
    );
  });

  it("keeps a typed path when a dialog is dismissed", async () => {
    // Arrange
    const api = new FakeProbeApi();
    await renderView(api);
    type("QDX file", "typed.qdx");

    // Act
    await click("Browse QDX file");

    // Assert
    expect(api.selectInputFile).toHaveBeenCalledTimes(1);
    expect(screen.getByLabelText("QDX file")).toHaveValue("typed.qdx");
  });

  it("sends a typed directory output path unchanged", async () => {
    // Arrange
    const api = new FakeProbeApi();
    await renderView(api);
    type("Report output", "C:\\out\\probe-run");

    // Act
    await runWithQdx();

    // Assert
    expect(api.runCalls()).toEqual([
      { qdx_path: "C:\\data\\in.qdx", out_path: "C:\\out\\probe-run" },
    ]);
  });

  it("omits a blank data-model or output field from the params", async () => {
    // Arrange
    const api = new FakeProbeApi();
    await renderView(api);
    type("Data-model QIF", "   ");

    // Act
    await runWithQdx();

    // Assert
    expect(api.runCalls()).toEqual([{ qdx_path: "C:\\data\\in.qdx" }]);
  });

  it("shows the required message and sends nothing for a blank QDX field", async () => {
    // Arrange
    const api = new FakeProbeApi();
    await renderView(api);

    // Act
    await click("Run Probe");

    // Assert
    expect(screen.getByRole("alert")).toHaveTextContent(QDX_REQUIRED_TEXT);
    expect(api.invoke).not.toHaveBeenCalled();
  });

  it("shows progress and sends task.cancel on Cancel", async () => {
    // Arrange
    const api = new FakeProbeApi();
    await renderView(api);
    await runWithQdx();
    await emit(api, progress("t1", null, "Opening"));
    const indeterminate = screen
      .getByRole("progressbar", { name: "Probe progress" })
      .hasAttribute("value");
    await emit(api, progress("t1", 0.5, "Reading entries"));

    // Act
    await click("Cancel Probe");

    // Assert
    expect(indeterminate).toBe(false);
    expect(
      screen.getByRole("progressbar", { name: "Probe progress" }),
    ).toHaveAttribute("value", "0.5");
    expect(screen.getByText("Reading entries")).toBeInTheDocument();
    expect(api.invoke).toHaveBeenLastCalledWith("task.cancel", {
      task_id: "t1",
    });
    expect(screen.getByText("Cancelling...")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Cancel Probe" })).toBeNull();
    expect(screen.getByLabelText("QDX file")).toBeDisabled();
  });

  it("shows the cancelled text when the task ends as cancelled", async () => {
    // Arrange
    const api = new FakeProbeApi();
    await renderView(api);
    await runWithQdx();
    await click("Cancel Probe");

    // Act
    await emit(api, {
      kind: "finished",
      taskId: "t1",
      outcome: "cancelled",
      error: { code: -32006, message: "cancelled" },
    });

    // Assert
    expect(screen.getByText(CANCELLED_TEXT)).toBeInTheDocument();
    expect(screen.queryByRole("progressbar")).toBeNull();
  });

  it("shows the report text in a pre block", async () => {
    // Arrange
    const api = new FakeProbeApi();
    await renderView(api);
    await runWithQdx();

    // Act
    await emit(api, succeeded("t1", RESULT_WITHOUT_OUTPUT));

    // Assert
    const report = screen.getByLabelText("Probe report");
    expect(report.tagName).toBe("PRE");
    expect(report.textContent).toBe(REPORT_TEXT);
    expect(screen.queryByRole("progressbar")).toBeNull();
  });

  it("shows the summary lines when an output path was given", async () => {
    // Arrange
    const api = new FakeProbeApi();
    await renderView(api);
    type("Report output", "C:\\out\\report.txt");
    await runWithQdx();

    // Act
    await emit(api, succeeded("t1", RESULT_WITH_ARTIFACTS));

    // Assert
    expect(
      screen.getByText("Wrote report: C:\\out\\report.txt"),
    ).toBeInTheDocument();
    expect(screen.getByText("Artifacts dir: C:\\out")).toBeInTheDocument();
    expect(screen.getByText("Saved 2 artifact(s).")).toBeInTheDocument();
  });

  it("omits the saved line when no artifact was written", async () => {
    // Arrange
    const api = new FakeProbeApi();
    await renderView(api);
    type("Report output", "C:\\out\\report.txt");
    await runWithQdx();

    // Act
    await emit(
      api,
      succeeded("t1", { ...RESULT_WITH_ARTIFACTS, artifacts: [] }),
    );

    // Assert
    expect(
      screen.getByText("Wrote report: C:\\out\\report.txt"),
    ).toBeInTheDocument();
    expect(screen.getByText("Artifacts dir: C:\\out")).toBeInTheDocument();
    expect(screen.queryByText(/^Saved /)).toBeNull();
  });

  it("shows no summary line without an output path", async () => {
    // Arrange
    const api = new FakeProbeApi();
    await renderView(api);
    await runWithQdx();

    // Act
    await emit(api, succeeded("t1", RESULT_WITHOUT_OUTPUT));

    // Assert
    expect(screen.getByLabelText("Probe report")).toBeInTheDocument();
    expect(screen.queryByText(/^Wrote report:/)).toBeNull();
    expect(screen.queryByText(/^Artifacts dir:/)).toBeNull();
    expect(screen.queryByText(/^Saved /)).toBeNull();
  });

  it("shows the not_found error inline naming the path without progress", async () => {
    // Arrange
    const api = new FakeProbeApi();
    api.invoke.mockResolvedValueOnce({
      ok: false,
      error: {
        code: -32003,
        message: "io error",
        data: { path: "C:\\data\\missing.qdx", reason: "not_found" },
      },
    });
    await renderView(api);

    // Act
    await runWithQdx("C:\\data\\missing.qdx");

    // Assert
    expect(screen.getByRole("alert")).toHaveTextContent(
      "QDX not found: C:\\data\\missing.qdx",
    );
    expect(screen.queryByRole("progressbar")).toBeNull();
    expect(screen.queryByRole("button", { name: "Cancel Probe" })).toBeNull();
    expect(screen.getByRole("button", { name: "Run Probe" })).toBeEnabled();
  });

  it("shows the could-not-start text for a response without a task id", async () => {
    // Arrange
    const api = new FakeProbeApi();
    api.invoke
      .mockResolvedValueOnce({ ok: true, result: null })
      .mockResolvedValueOnce({ ok: true, result: { task_id: 7 } });
    await renderView(api);

    // Act
    await runWithQdx();
    const first = screen.getByRole("alert").textContent;
    await click("Run Probe");

    // Assert
    expect(first).toBe("The probe could not be started.");
    expect(screen.getByRole("alert")).toHaveTextContent(
      "The probe could not be started.",
    );
    expect(screen.queryByRole("progressbar")).toBeNull();
  });

  it("blocks Run Probe until the service is ready and on a fatal status", async () => {
    // Arrange
    const api = new FakeProbeApi();
    api.status = "starting";
    await renderView(api);
    const whileStarting = screen.getByRole("button", { name: "Run Probe" });
    const startingDisabled = whileStarting.hasAttribute("disabled");
    const startingText = screen.queryByText(STARTING_TEXT) !== null;

    // Act
    emitStatus(api, "ready");
    const readyEnabled = !whileStarting.hasAttribute("disabled");
    emitStatus(api, "fatal");

    // Assert
    expect(startingDisabled).toBe(true);
    expect(startingText).toBe(true);
    expect(readyEnabled).toBe(true);
    expect(screen.getByText(FATAL_TEXT)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Run Probe" })).toBeDisabled();
    expect(screen.getByLabelText("QDX file")).toBeDisabled();
  });

  it("renders no status role and unsubscribes on unmount", async () => {
    // Arrange
    const api = new FakeProbeApi();
    let resolveStatus: (status: ProbeServiceStatus) => void = () => undefined;
    api.getStatus.mockReturnValueOnce(
      new Promise<ProbeServiceStatus>((resolve) => {
        resolveStatus = resolve;
      }),
    );
    const unmount = await renderView(api);
    const statusRoles = screen.queryAllByRole("status").length;
    const tabs = screen.queryAllByRole("tab").length;
    const subscribed = api.statusListeners.size;

    // Act
    unmount();
    // The status read resolves after the unmount and must change nothing.
    resolveStatus("ready");
    await settle();

    // Assert
    expect(statusRoles).toBe(0);
    expect(tabs).toBe(0);
    expect(subscribed).toBe(1);
    expect(api.statusListeners.size).toBe(0);
    expect(api.notificationListeners.size).toBe(0);
  });
});
