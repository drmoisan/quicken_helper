import type { ConvertRunParams } from "../../shared/protocol/v1-methods";
import type { ConvertDialogOptions } from "./convertApi";
import type { ConvertForm, OutputFormat } from "./convertTypes";

/** The options of the input file dialog, equal to the Tk Browse button. */
export const INPUT_DIALOG_OPTIONS: ConvertDialogOptions = {
  title: "Select input file",
  filters: [
    { name: "QIF / QFX files", extensions: ["qif", "qfx", "ofx"] },
    { name: "QIF files", extensions: ["qif"] },
    { name: "QFX/OFX files", extensions: ["qfx", "ofx"] },
    { name: "All files", extensions: ["*"] },
  ],
};

/**
 * Return the options of the output file dialog for a format, equal to the Tk Browse button.
 *
 * @param format The current output format.
 * @returns The title, default extension, and filters.
 */
export function outputDialogOptions(
  format: OutputFormat,
): ConvertDialogOptions {
  return format === "qif"
    ? {
        title: "Select output file",
        defaultExtension: ".qif",
        filters: [
          { name: "QIF files", extensions: ["qif"] },
          { name: "All files", extensions: ["*"] },
        ],
      }
    : {
        title: "Select output file",
        defaultExtension: ".csv",
        filters: [
          { name: "CSV files", extensions: ["csv"] },
          { name: "All files", extensions: ["*"] },
        ],
      };
}

/**
 * Return the member of `values` equal to `value`, or the first member when none matches.
 *
 * @param values The allowed values, with at least one member.
 * @param value The text a select control reports.
 * @returns The typed choice.
 */
export function parseChoice<T extends string>(
  values: readonly [T, ...T[]],
  value: string,
): T {
  return values.find((candidate) => candidate === value) ?? values[0];
}

/** The message for an empty input path; identical to the Tk text. */
export const INPUT_PATH_MESSAGE = "Please select a valid input QIF file.";
/** The message for an empty output path; identical to the Tk text. */
export const OUTPUT_PATH_MESSAGE = "Please choose an output file.";

/** A form validation failure naming the offending field. */
export interface FormValidationError {
  readonly field: "input_path" | "output_path";
  readonly message: string;
}

/**
 * Split payee filter text into filters: commas become newlines, each line is trimmed, and
 * empty entries are dropped (`ConvertTab._parse_payee_filters`).
 *
 * @param text The raw payee text.
 * @returns The non-empty trimmed filters, in order.
 */
export function parsePayeeFilters(text: string): string[] {
  return text
    .replace(/,/g, "\n")
    .split(/\r\n|\r|\n/)
    .map((entry) => entry.trim())
    .filter((entry) => entry !== "");
}

/** Return the index in `path` where its last segment starts (after the last `/` or `\`). */
function lastSegmentStart(path: string): number {
  return Math.max(path.lastIndexOf("/"), path.lastIndexOf("\\")) + 1;
}

/** Return the suffix of the last segment of `path` by the rule of `Path.suffix`. */
function suffixOf(path: string): string {
  const segment = path.slice(lastSegmentStart(path));
  const dot = segment.lastIndexOf(".");
  return dot > 0 && dot < segment.length - 1 ? segment.slice(dot) : "";
}

/** Return `path` with `extension` replacing its suffix, or appended when it has none. */
function withExtension(path: string, extension: string): string {
  const suffix = suffixOf(path);
  return path.slice(0, path.length - suffix.length) + extension;
}

/**
 * Derive the output path for an output format, by the rules of
 * `ConvertTab._update_output_extension` (pure string logic; no Node `path`).
 *
 * @param inputPath The input path text.
 * @param outputPath The current output path text.
 * @param format The output format whose extension is wanted.
 * @returns The new output path text; `outputPath` itself when it must not change.
 */
export function deriveOutputPath(
  inputPath: string,
  outputPath: string,
  format: OutputFormat,
): string {
  const desired = format === "csv" ? ".csv" : ".qif";
  const current = outputPath.trim();
  if (current === "") {
    const input = inputPath.trim();
    return input === "" ? outputPath : withExtension(input, desired);
  }
  const suffix = suffixOf(current).toLowerCase();
  if (suffix === "" || suffix === ".csv" || suffix === ".qif") {
    return withExtension(current, desired);
  }
  return outputPath;
}

/**
 * Validate the form with the exact Tk messages; the input path is checked first.
 *
 * @param form The form.
 * @returns The first failure, or null when the form is valid.
 */
export function validateForm(form: ConvertForm): FormValidationError | null {
  if (form.inputPath.trim() === "") {
    return { field: "input_path", message: INPUT_PATH_MESSAGE };
  }
  if (form.outputPath.trim() === "") {
    return { field: "output_path", message: OUTPUT_PATH_MESSAGE };
  }
  return null;
}

/**
 * Build the `convert.run` params. `encoding` is never sent; `overwrite: true` is sent when
 * the output path came from the save dialog or `overwrite` is requested.
 *
 * @param form The validated form.
 * @param overwrite True after the user confirmed an overwrite.
 * @returns The request params.
 */
export function buildConvertParams(
  form: ConvertForm,
  overwrite = false,
): ConvertRunParams {
  const dateFrom = form.dateFrom.trim();
  const dateTo = form.dateTo.trim();
  return {
    input_path: form.inputPath.trim(),
    output_path: form.outputPath.trim(),
    output_format: form.outputFormat,
    csv_profile: form.csvProfile,
    explode_splits: form.explodeSplits,
    ...(dateFrom === "" ? {} : { date_from: dateFrom }),
    ...(dateTo === "" ? {} : { date_to: dateTo }),
    payee_queries: parsePayeeFilters(form.payeeText),
    payee_match_mode: form.matchMode,
    payee_case_sensitive: form.caseSensitive,
    payee_combine: form.combineMode,
    ...(overwrite || form.outputFromDialog ? { overwrite: true } : {}),
  };
}
