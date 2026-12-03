/** Form model, option constants, defaults, and result and error shapes of the Convert view. */

/** Output formats offered by the form; they equal the `output_format` enum of the schema. */
export const OUTPUT_FORMATS = ["csv", "qif"] as const;
/** CSV profiles; they equal the `csv_profile` enum of the schema. */
export const CSV_PROFILES = [
  "default",
  "quicken-windows",
  "quicken-mac",
] as const;
/** Payee match modes; they equal the `payee_match_mode` enum of the schema. */
export const MATCH_MODES = [
  "contains",
  "exact",
  "startswith",
  "endswith",
  "glob",
  "regex",
] as const;
/** Payee combine modes; they equal the `payee_combine` enum of the schema. */
export const COMBINE_MODES = ["any", "all"] as const;

/** An output format of the form. */
export type OutputFormat = (typeof OUTPUT_FORMATS)[number];
/** A CSV profile of the form. */
export type CsvProfile = (typeof CSV_PROFILES)[number];
/** A payee match mode of the form. */
export type MatchMode = (typeof MATCH_MODES)[number];
/** A payee combine mode of the form. */
export type CombineMode = (typeof COMBINE_MODES)[number];

/** The user-editable form. Text is stored untrimmed. */
export interface ConvertForm {
  readonly inputPath: string;
  readonly outputPath: string;
  /** True when the output path came from the native save dialog (already confirmed). */
  readonly outputFromDialog: boolean;
  readonly outputFormat: OutputFormat;
  readonly csvProfile: CsvProfile;
  readonly explodeSplits: boolean;
  readonly payeeText: string;
  readonly matchMode: MatchMode;
  readonly caseSensitive: boolean;
  readonly combineMode: CombineMode;
  readonly dateFrom: string;
  readonly dateTo: string;
}

/** The form defaults, equal to the Tk defaults. */
export const DEFAULT_FORM: ConvertForm = {
  inputPath: "",
  outputPath: "",
  outputFromDialog: false,
  outputFormat: "csv",
  csvProfile: "default",
  explodeSplits: false,
  payeeText: "",
  matchMode: "contains",
  caseSensitive: false,
  combineMode: "any",
  dateFrom: "",
  dateTo: "",
};

/** The parse statistics of a successful conversion. */
export interface ConvertStats {
  readonly lines_read?: number;
  readonly transactions_parsed?: number;
  readonly transactions_skipped?: number;
  readonly errors?: readonly string[];
}

/** The result of a successful `convert.run` task; every field may be missing. */
export interface ConvertResult {
  readonly output_path?: string;
  readonly transactions_written?: number;
  readonly stats?: ConvertStats | null;
}

/** An error as the view receives it, from a response or a failed task. */
export interface ConvertError {
  readonly code: number;
  readonly message: string;
  readonly data?: unknown;
}
