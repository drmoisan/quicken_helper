import type {
  ProbeRunFinishedResult,
  ProbeRunParams,
} from "../../shared/protocol/v1-grocery";
import type { ProbeDialogOptions } from "./probeApi";

/** The three path fields of the Probe view, as typed. */
export interface ProbeForm {
  readonly qdxPath: string;
  readonly dataModelPath: string;
  readonly outPath: string;
}

/** The form before any user action. */
export const EMPTY_FORM: ProbeForm = {
  qdxPath: "",
  dataModelPath: "",
  outPath: "",
};

/** The options of the QDX file dialog. */
export const QDX_DIALOG_OPTIONS: ProbeDialogOptions = {
  title: "Select QDX file",
  filters: [{ name: "QDX files", extensions: ["qdx"] }],
};

/** The options of the data-model QIF file dialog. */
export const QIF_DIALOG_OPTIONS: ProbeDialogOptions = {
  title: "Select data-model QIF file",
  filters: [{ name: "QIF files", extensions: ["qif"] }],
};

/** The options of the report output dialog; a directory path is typed, not browsed. */
export const REPORT_DIALOG_OPTIONS: ProbeDialogOptions = {
  title: "Select report output file",
  filters: [{ name: "Text files", extensions: ["txt"] }],
};

/**
 * Build the `probe.run` params from the form. A blank data-model or output field is
 * omitted; a typed output path, including a directory path, is sent as typed.
 *
 * @param form The form values.
 * @returns The params of `probe.run`.
 */
export function buildProbeParams(form: ProbeForm): ProbeRunParams {
  const dataModelPath = form.dataModelPath.trim();
  const outPath = form.outPath.trim();
  return {
    qdx_path: form.qdxPath.trim(),
    ...(dataModelPath === "" ? {} : { data_model_path: dataModelPath }),
    ...(outPath === "" ? {} : { out_path: outPath }),
  };
}

/** Return `value` when it is a string or null, or undefined otherwise. */
function stringOrNull(value: unknown): string | null | undefined {
  return typeof value === "string" || value === null ? value : undefined;
}

/**
 * Validate the `task.finished` result of `probe.run`.
 *
 * @param result The unvalidated result.
 * @returns The typed result, or null when a member is missing or has another type.
 */
export function readProbeResult(
  result: unknown,
): ProbeRunFinishedResult | null {
  if (typeof result !== "object" || result === null) {
    return null;
  }
  const reportText: unknown = Reflect.get(result, "report_text");
  const reportPath = stringOrNull(Reflect.get(result, "report_path"));
  const artifactsDir = stringOrNull(Reflect.get(result, "artifacts_dir"));
  const artifacts: unknown = Reflect.get(result, "artifacts");
  if (
    typeof reportText !== "string" ||
    reportPath === undefined ||
    artifactsDir === undefined ||
    !Array.isArray(artifacts)
  ) {
    return null;
  }
  const names = artifacts.filter(
    (name): name is string => typeof name === "string",
  );
  // An artifact entry that is not a string makes the whole result malformed.
  return names.length === artifacts.length
    ? {
        report_text: reportText,
        report_path: reportPath,
        artifacts_dir: artifactsDir,
        artifacts: names,
      }
    : null;
}

/**
 * Return the summary lines the probe CLI prints after a run that wrote its output.
 *
 * @param result The finished result.
 * @returns No line when no output path was given; otherwise the report line, the
 *   artifacts-directory line, and, when at least one artifact was written, the saved line.
 */
export function summaryLines(result: ProbeRunFinishedResult): string[] {
  if (result.report_path === null || result.artifacts_dir === null) {
    return [];
  }
  const lines = [
    `Wrote report: ${result.report_path}`,
    `Artifacts dir: ${result.artifacts_dir}`,
  ];
  if (result.artifacts.length > 0) {
    lines.push(`Saved ${String(result.artifacts.length)} artifact(s).`);
  }
  return lines;
}
