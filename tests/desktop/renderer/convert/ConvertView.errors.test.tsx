/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, render, screen } from "@testing-library/react";

import type { ConvertServiceStatus } from "../../../../desktop/renderer/convert/convertApi";
import { ConvertView } from "../../../../desktop/renderer/convert/ConvertView";
import {
  click,
  emitStatus,
  fillAndRun,
  logText,
  renderView,
  type,
  FakeConvertApi,
} from "../../support/convert-view-harness";

const GENERIC = "The conversion could not be started.";
const FATAL =
  "The conversion service is not available. Restart the application.";

// Component tests of the Convert view: errors answered by convert.run, the overwrite
// confirmation, the service status, and the subscription lifecycle.
describe("ConvertView errors, overwrite, and status", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  describe("errors answered by convert.run", () => {
    it("maps -32602 with data.field input_path to the input message", async () => {
      const api = new FakeConvertApi();
      api.failNext(-32602, "invalid params", { field: "input_path" });
      await renderView(api);

      await fillAndRun();

      expect(screen.getByRole("alert")).toHaveTextContent(
        "Please select a valid input QIF file.",
      );
      expect(screen.getByLabelText("Input file")).toHaveAttribute(
        "aria-invalid",
        "true",
      );
      expect(screen.getByLabelText("Input file")).toHaveValue(
        "C:\\data\\in.qif",
      );
      expect(
        screen.getByRole("button", { name: "Run Conversion" }),
      ).toBeEnabled();
    });

    it("maps -32602 with data.field output_path to the output message", async () => {
      const api = new FakeConvertApi();
      api.failNext(-32602, "invalid params", { field: "output_path" });
      await renderView(api);

      await fillAndRun();

      expect(screen.getByRole("alert")).toHaveTextContent(
        "Please choose an output file.",
      );
      expect(screen.getByLabelText("Output file")).toHaveAttribute(
        "aria-invalid",
        "true",
      );
    });

    it.each([
      [
        -32007,
        "busy",
        "Another operation is running. Try again when it finishes.",
      ],
      [-32002, "invalid_state", "invalid_state"],
      [-32003, "io_error", "io_error"],
      [-32700, "parse error", `${GENERIC} parse error`],
      [-32603, "internal error", `${GENERIC} internal error`],
    ])("shows the banner for code %i", async (code, message, expected) => {
      const api = new FakeConvertApi();
      api.failNext(code, message);
      await renderView(api);

      await fillAndRun();

      expect(screen.getByRole("alert")).toHaveTextContent(expected);
      expect(screen.getByLabelText("Input file")).toHaveValue(
        "C:\\data\\in.qif",
      );
      expect(
        screen.getByRole("button", { name: "Run Conversion" }),
      ).toBeEnabled();
    });

    it("treats -32006 from convert.run as cancelled", async () => {
      const api = new FakeConvertApi();
      api.failNext(-32006, "task_cancelled");
      await renderView(api);

      await fillAndRun();

      expect(screen.getAllByText("Conversion cancelled.")).toHaveLength(2);
    });

    it("ignores -32005 from convert.run and returns to idle", async () => {
      const api = new FakeConvertApi();
      api.failNext(-32005, "task_not_found");
      await renderView(api);

      await fillAndRun();

      expect(screen.queryByRole("alert")).toBeNull();
      expect(
        screen.getByRole("button", { name: "Run Conversion" }),
      ).toBeEnabled();
    });

    it("shows the generic text with the message for a rejected invoke", async () => {
      const api = new FakeConvertApi();
      api.invoke.mockRejectedValueOnce(new Error("pipe closed"));
      await renderView(api);

      await fillAndRun();

      expect(screen.getByRole("alert")).toHaveTextContent(
        `${GENERIC} pipe closed`,
      );
      expect(screen.getByLabelText("Output file")).toHaveValue(
        "C:\\data\\out.csv",
      );
    });

    it("shows the generic text alone for a rejection that is not an Error", async () => {
      const api = new FakeConvertApi();
      api.invoke.mockRejectedValueOnce("boom");
      await renderView(api);

      await fillAndRun();

      expect(screen.getByRole("alert").textContent).toBe(GENERIC);
    });

    it.each([[{}], [null]])(
      "shows the generic text when the result %j carries no task id",
      async (result) => {
        const api = new FakeConvertApi();
        api.invoke.mockResolvedValueOnce({ ok: true, result });
        await renderView(api);

        await fillAndRun();

        expect(screen.getByRole("alert").textContent).toBe(GENERIC);
      },
    );
  });

  describe("overwrite confirmation", () => {
    const exists = (api: FakeConvertApi): void => {
      api.failNext(-32003, "io_error", {
        path: "C:\\data\\out.csv",
        reason: "exists",
      });
    };

    it("asks for confirmation and re-sends with overwrite true on confirm", async () => {
      // Arrange
      const api = new FakeConvertApi();
      exists(api);
      await renderView(api);

      // Act
      await fillAndRun();

      // Assert
      expect(
        screen.getByText(
          "The file already exists: C:\\data\\out.csv. Do you want to overwrite it?",
        ),
      ).toBeInTheDocument();
      expect(api.convertParams(0)).not.toHaveProperty("overwrite");

      await click("Overwrite");

      expect(api.convertParams(1)).toMatchObject({ overwrite: true });
      expect(
        screen.getByRole("button", { name: "Cancel" }),
      ).toBeInTheDocument();
    });

    it("returns to idle with no message on decline", async () => {
      const api = new FakeConvertApi();
      exists(api);
      await renderView(api);
      await fillAndRun();

      await click("Do not overwrite");

      expect(screen.queryByRole("alertdialog")).toBeNull();
      expect(screen.queryByRole("alert")).toBeNull();
      expect(
        screen.getByRole("button", { name: "Run Conversion" }),
      ).toBeEnabled();
      expect(api.invoke).toHaveBeenCalledTimes(1);
    });

    it("sends overwrite true directly for a dialog-chosen output path", async () => {
      const api = new FakeConvertApi();
      api.selectOutputFile.mockResolvedValueOnce("C:\\chosen.csv");
      await renderView(api);
      type("Input file", "in.qif");
      await click("Browse output file");

      await click("Run Conversion");

      expect(api.convertParams()).toMatchObject({
        output_path: "C:\\chosen.csv",
        overwrite: true,
      });
    });
  });

  describe("service status", () => {
    it("shows the starting message and disables Run until the service is ready", async () => {
      // Arrange
      const api = new FakeConvertApi();
      api.status = "starting";

      // Act
      await renderView(api);

      // Assert
      expect(
        screen.getByText("Waiting for the conversion service..."),
      ).toBeInTheDocument();
      expect(
        screen.getByRole("button", { name: "Run Conversion" }),
      ).toBeDisabled();

      await emitStatus(api, "ready");
      expect(
        screen.queryByText("Waiting for the conversion service..."),
      ).toBeNull();
      expect(
        screen.getByRole("button", { name: "Run Conversion" }),
      ).toBeEnabled();
    });

    it("shows the fatal message and disables every control", async () => {
      const api = new FakeConvertApi();
      api.status = "fatal";

      await renderView(api);

      expect(screen.getByText(FATAL)).toBeInTheDocument();
      expect(
        screen.getByRole("button", { name: "Run Conversion" }),
      ).toBeDisabled();
      expect(screen.getByLabelText("Input file")).toBeDisabled();
      expect(
        screen.getByRole("button", { name: "Browse input file" }),
      ).toBeDisabled();
      expect(screen.getByLabelText("Match mode")).toBeDisabled();
    });

    it("fails a running task when the status changes to fatal", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      await fillAndRun();

      await emitStatus(api, "fatal");

      expect(screen.getByRole("alert")).toHaveTextContent(FATAL);
      expect(logText()).toBe(`ERROR: ${FATAL}`);
      expect(
        screen.getByRole("button", { name: "Run Conversion" }),
      ).toBeDisabled();
      expect(screen.getByLabelText("Input file")).toBeDisabled();
    });
  });

  describe("lifecycle", () => {
    it("unsubscribes on unmount and ignores a late status", async () => {
      // Arrange
      const api = new FakeConvertApi();
      let resolveStatus: (status: ConvertServiceStatus) => void = () =>
        undefined;
      api.getStatus.mockImplementationOnce(
        () =>
          new Promise<ConvertServiceStatus>((resolve) => {
            resolveStatus = resolve;
          }),
      );
      const { unmount } = render(<ConvertView api={api} />);

      // Act
      unmount();
      await act(async () => {
        resolveStatus("ready");
        await Promise.resolve();
      });

      // Assert
      expect(api.notificationListeners.size).toBe(0);
      expect(api.statusListeners.size).toBe(0);
    });
  });
});
