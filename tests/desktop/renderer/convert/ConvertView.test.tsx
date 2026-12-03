/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, fireEvent, screen } from "@testing-library/react";

import type { ConvertInvokeOutcome } from "../../../../desktop/renderer/convert/convertApi";
import {
  COMBINE_MODES,
  CSV_PROFILES,
  MATCH_MODES,
} from "../../../../desktop/renderer/convert/convertTypes";
import {
  click,
  emit,
  fillAndRun,
  logText,
  progress,
  renderView,
  succeeded,
  type,
  FakeConvertApi,
} from "../../support/convert-view-harness";

// Component tests of the Convert view: layout, file selection, start, progress, results,
// and cancellation, over a fake interface with a manual notification emitter.
describe("ConvertView", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  describe("form defaults and layout", () => {
    it("renders the Tk defaults, hint, label, and no Quit control", async () => {
      // Arrange
      const api = new FakeConvertApi();

      // Act
      await renderView(api);

      // Assert
      expect(screen.getByLabelText("Input file")).toHaveValue("");
      expect(screen.getByLabelText("Output file")).toHaveValue("");
      expect(screen.getByRole("radio", { name: "CSV" })).toBeChecked();
      expect(screen.getByRole("radio", { name: "QIF" })).not.toBeChecked();
      expect(screen.getByLabelText("CSV profile")).toHaveValue("default");
      expect(
        screen.getByLabelText("Explode splits (CSV only)"),
      ).not.toBeChecked();
      expect(screen.getByLabelText("Match mode")).toHaveValue("contains");
      expect(screen.getByLabelText("Case sensitive")).not.toBeChecked();
      expect(screen.getByLabelText("Combine")).toHaveValue("any");
      expect(
        screen.getByText("(Formats: mm/dd'yy, mm/dd/yyyy, yyyy-mm-dd)"),
      ).toBeInTheDocument();
      expect(screen.queryByRole("button", { name: /quit/i })).toBeNull();
      expect(
        screen.getByRole("button", { name: "Run Conversion" }),
      ).toBeEnabled();
    });

    it.each([
      ["CSV profile", CSV_PROFILES],
      ["Match mode", MATCH_MODES],
      ["Combine", COMBINE_MODES],
    ])("lists the constants as the options of %s", async (label, values) => {
      // Arrange
      const api = new FakeConvertApi();
      await renderView(api);

      // Act
      const options = Array.from(
        screen.getByLabelText(label).querySelectorAll("option"),
      ).map((option) => option.value);

      // Assert
      expect(options).toEqual([...values]);
    });
  });

  describe("file selection", () => {
    it("sets the input path from Browse and does not derive the output", async () => {
      const api = new FakeConvertApi();
      api.selectInputFile.mockResolvedValueOnce("C:\\data\\in.qif");
      await renderView(api);

      await click("Browse input file");

      expect(screen.getByLabelText("Input file")).toHaveValue(
        "C:\\data\\in.qif",
      );
      expect(screen.getByLabelText("Output file")).toHaveValue("");
      expect(api.selectInputFile.mock.calls[0]?.[0].title).toBe(
        "Select input file",
      );
    });

    it("leaves the field unchanged when the input dialog is cancelled", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      type("Input file", "keep.qif");

      await click("Browse input file");

      expect(screen.getByLabelText("Input file")).toHaveValue("keep.qif");
    });

    it("sets the output path from Browse with the options of the format", async () => {
      const api = new FakeConvertApi();
      api.selectOutputFile.mockResolvedValueOnce("C:\\o.csv");
      await renderView(api);

      await click("Browse output file");

      expect(screen.getByLabelText("Output file")).toHaveValue("C:\\o.csv");
      expect(api.selectOutputFile.mock.calls[0]?.[0].defaultExtension).toBe(
        ".csv",
      );
    });

    it("leaves the output unchanged when the output dialog is cancelled", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      type("Output file", "keep.csv");

      await click("Browse output file");

      expect(screen.getByLabelText("Output file")).toHaveValue("keep.csv");
    });

    it("derives the output extension when the format changes", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      type("Input file", "C:\\data\\in.qif");

      fireEvent.click(screen.getByRole("radio", { name: "QIF" }));
      expect(screen.getByLabelText("Output file")).toHaveValue(
        "C:\\data\\in.qif",
      );
      fireEvent.click(screen.getByRole("radio", { name: "CSV" }));

      expect(screen.getByLabelText("Output file")).toHaveValue(
        "C:\\data\\in.csv",
      );
    });

    it("asks the save dialog for a QIF file after the format changes to QIF", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      fireEvent.click(screen.getByRole("radio", { name: "QIF" }));

      await click("Browse output file");

      expect(api.selectOutputFile.mock.calls[0]?.[0].defaultExtension).toBe(
        ".qif",
      );
    });

    it("disables the CSV profile and explode controls for format QIF", async () => {
      const api = new FakeConvertApi();
      await renderView(api);

      fireEvent.click(screen.getByRole("radio", { name: "QIF" }));

      expect(screen.getByLabelText("CSV profile")).toBeDisabled();
      expect(screen.getByLabelText("Explode splits (CSV only)")).toBeDisabled();
    });
  });

  describe("starting a run", () => {
    it("sends every option change to convert.run", async () => {
      // Arrange
      const api = new FakeConvertApi();
      await renderView(api);
      type("Payee filters (comma or newline separated):", "acme, bob");
      fireEvent.change(screen.getByLabelText("Match mode"), {
        target: { value: "regex" },
      });
      fireEvent.click(screen.getByLabelText("Case sensitive"));
      fireEvent.change(screen.getByLabelText("Combine"), {
        target: { value: "all" },
      });
      fireEvent.change(screen.getByLabelText("CSV profile"), {
        target: { value: "quicken-mac" },
      });
      fireEvent.click(screen.getByLabelText("Explode splits (CSV only)"));
      type("Date from", "2020-01-01");
      type("Date to", "2020-12-31");

      // Act
      await fillAndRun();

      // Assert
      expect(api.convertParams()).toEqual({
        input_path: "C:\\data\\in.qif",
        output_path: "C:\\data\\out.csv",
        output_format: "csv",
        csv_profile: "quicken-mac",
        explode_splits: true,
        date_from: "2020-01-01",
        date_to: "2020-12-31",
        payee_queries: ["acme", "bob"],
        payee_match_mode: "regex",
        payee_case_sensitive: true,
        payee_combine: "all",
      });
    });

    it("rejects an empty input path with the exact message and no call", async () => {
      const api = new FakeConvertApi();
      await renderView(api);

      await click("Run Conversion");

      expect(screen.getByRole("alert")).toHaveTextContent(
        "Please select a valid input QIF file.",
      );
      expect(api.invoke).not.toHaveBeenCalled();
      expect(screen.getByLabelText("Input file")).toHaveAttribute(
        "aria-invalid",
        "true",
      );
    });

    it("rejects an empty output path with the exact message and no call", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      type("Input file", "in.qif");

      await click("Run Conversion");

      expect(screen.getByRole("alert")).toHaveTextContent(
        "Please choose an output file.",
      );
      expect(api.invoke).not.toHaveBeenCalled();
      expect(screen.getByLabelText("Output file")).toHaveAttribute(
        "aria-invalid",
        "true",
      );
    });

    it("disables Run and the form while a task is active", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      await fillAndRun();

      expect(
        screen.getByRole("button", { name: "Run Conversion" }),
      ).toBeDisabled();
      expect(screen.getByLabelText("Input file")).toBeDisabled();
      expect(screen.getByRole("button", { name: "Cancel" })).toBeEnabled();
    });
  });

  describe("progress and results", () => {
    it("replays a notification that arrives before the response resolves", async () => {
      // Arrange
      const api = new FakeConvertApi();
      let resolveInvoke: (outcome: ConvertInvokeOutcome) => void = () =>
        undefined;
      api.invoke.mockImplementationOnce(
        () =>
          new Promise<ConvertInvokeOutcome>((resolve) => {
            resolveInvoke = resolve;
          }),
      );
      await renderView(api);
      await fillAndRun();

      // Act
      await emit(api, progress("t1", 0.25, "Loading input"));
      await act(async () => {
        resolveInvoke({ ok: true, result: { task_id: "t1" } });
        await Promise.resolve();
      });

      // Assert
      // The message appears in the progress area and in the log.
      expect(screen.getAllByText("Loading input")).toHaveLength(2);
      expect(screen.getByRole("progressbar")).toHaveAttribute("value", "0.25");
    });

    it("shows an indeterminate bar for a null fraction", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      await fillAndRun();

      await emit(api, progress("t1", null, "Working"));

      expect(screen.getByRole("progressbar")).not.toHaveAttribute("value");
      expect(logText()).toBe("Working");
    });

    it("ignores notifications of another task", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      await fillAndRun();

      await emit(api, progress("other", 0.9, "Foreign"));
      await emit(api, succeeded("other"));

      expect(screen.queryByText("Foreign")).toBeNull();
      expect(
        screen.getByRole("button", { name: "Cancel" }),
      ).toBeInTheDocument();
    });

    it("shows the success line, log, and warnings of a successful result", async () => {
      // Arrange
      const api = new FakeConvertApi();
      await renderView(api);
      await fillAndRun();

      // Act
      await emit(
        api,
        succeeded("t1", {
          output_path: "C:\\data\\out.csv",
          transactions_written: 2,
          stats: {
            lines_read: 12,
            transactions_parsed: 3,
            transactions_skipped: 1,
            errors: ["bad date"],
          },
        }),
      );

      // Assert
      expect(
        screen.getByText("CSV written: C:\\data\\out.csv"),
      ).toBeInTheDocument();
      expect(
        screen.getByRole("list", { name: "Parse warnings" }),
      ).toHaveTextContent("bad date");
      expect(logText()).toBe(
        [
          "Parsed 3 transactions (lines=12, skipped=1).",
          "Parse warnings:",
          "- bad date",
          "Transactions after filters: 2",
          "Writing CSV (flattened) → C:\\data\\out.csv",
        ].join("\n"),
      );
      expect(
        screen.getByRole("button", { name: "Run Conversion" }),
      ).toBeEnabled();
    });

    it("shows the submitted path when a success has no output path", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      await fillAndRun();

      await emit(api, succeeded("t1"));

      expect(
        screen.getByText("CSV written: C:\\data\\out.csv"),
      ).toBeInTheDocument();
    });

    it("labels a QIF success as Filtered QIF written", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      fireEvent.click(screen.getByRole("radio", { name: "QIF" }));
      await fillAndRun("in.qif", "out.qif");

      await emit(api, succeeded("t1", { output_path: "out.qif" }));

      expect(
        screen.getByText("Filtered QIF written: out.qif"),
      ).toBeInTheDocument();
    });

    it("shows the banner and an ERROR log line for a failed task", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      await fillAndRun();

      await emit(api, {
        kind: "finished",
        taskId: "t1",
        outcome: "failed",
        error: {
          code: -32004,
          message: "input_parse_error",
          data: { detail: "line 4 is invalid", step: "load" },
        },
      });

      expect(screen.getByRole("alert")).toHaveTextContent(
        "Conversion failed at step load: line 4 is invalid",
      );
      expect(logText()).toBe(
        "ERROR: Conversion failed at step load: line 4 is invalid",
      );
      expect(
        screen.getByRole("button", { name: "Run Conversion" }),
      ).toBeEnabled();
    });

    it("shows Conversion cancelled. for a cancelled outcome without an alert", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      await fillAndRun();

      await emit(api, { kind: "finished", taskId: "t1", outcome: "cancelled" });

      expect(screen.getAllByText("Conversion cancelled.")).toHaveLength(2);
      expect(screen.queryByRole("alert")).toBeNull();
    });

    it("clears the previous log at the next run", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      await fillAndRun();
      await emit(api, progress("t1", 0.5, "First run"));
      await emit(api, succeeded("t1"));

      await click("Run Conversion");

      expect(logText()).toBe("");
    });
  });

  describe("cancellation", () => {
    it("sends task.cancel, shows Cancelling..., and resolves to the finished outcome", async () => {
      // Arrange
      const api = new FakeConvertApi();
      await renderView(api);
      await fillAndRun();

      // Act
      await click("Cancel");

      // Assert
      expect(api.invoke).toHaveBeenLastCalledWith("task.cancel", {
        task_id: "t1",
      });
      expect(screen.getByText("Cancelling...")).toBeInTheDocument();
      expect(screen.queryByRole("button", { name: "Cancel" })).toBeNull();

      await emit(api, succeeded("t1", { output_path: "o.csv" }));
      expect(screen.getByText("CSV written: o.csv")).toBeInTheDocument();
    });

    it("ignores a -32005 answer to task.cancel", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      await fillAndRun();
      api.failNext(-32005, "task_not_found");

      await click("Cancel");
      await emit(api, { kind: "finished", taskId: "t1", outcome: "cancelled" });

      expect(screen.queryByRole("alert")).toBeNull();
      expect(screen.getAllByText("Conversion cancelled.")).toHaveLength(2);
    });

    it("ignores a rejected task.cancel", async () => {
      const api = new FakeConvertApi();
      await renderView(api);
      await fillAndRun();
      api.invoke.mockRejectedValueOnce(new Error("transport"));

      await click("Cancel");
      await emit(api, succeeded("t1"));

      expect(screen.queryByRole("alert")).toBeNull();
      expect(screen.getByText(/CSV written:/)).toBeInTheDocument();
    });
  });
});
