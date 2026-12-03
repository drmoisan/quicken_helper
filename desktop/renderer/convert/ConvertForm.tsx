import { type JSX } from "react";

import { parseChoice } from "./convertParams";
import {
  COMBINE_MODES,
  CSV_PROFILES,
  MATCH_MODES,
  OUTPUT_FORMATS,
  type ConvertForm,
} from "./convertTypes";

/** The fields a form edit may change. */
export type FormPatch = Partial<Omit<ConvertForm, "outputFromDialog">>;

/** Properties of the form fields component. */
export interface ConvertFormFieldsProps {
  readonly form: ConvertForm;
  /** True when every control is disabled (a task is active or the service failed). */
  readonly disabled: boolean;
  /** The field that carries the validation error, if any. */
  readonly invalidField: "input_path" | "output_path" | null;
  readonly onEdit: (patch: FormPatch) => void;
  readonly onBrowseInput: () => void;
  readonly onBrowseOutput: () => void;
}

/** The format hint shown beside the date fields; identical to the Tk text. */
const DATE_HINT = "(Formats: mm/dd'yy, mm/dd/yyyy, yyyy-mm-dd)";

/** Properties of a labelled select control. */
interface SelectFieldProps<T extends string> {
  readonly label: string;
  readonly value: T;
  readonly options: readonly [T, ...T[]];
  readonly disabled: boolean;
  readonly onChange: (value: T) => void;
}

/** A labelled select whose options come from a constant list. */
function SelectField<T extends string>({
  label,
  value,
  options,
  disabled,
  onChange,
}: SelectFieldProps<T>): JSX.Element {
  return (
    <label>
      {label}
      <select
        value={value}
        disabled={disabled}
        onChange={(event) => {
          onChange(parseChoice(options, event.target.value));
        }}
      >
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </label>
  );
}

/**
 * The input and output rows: a path text field and a Browse button each.
 *
 * @param props The component properties.
 * @returns The rendered path rows.
 */
function PathFields({
  form,
  disabled,
  invalidField,
  onEdit,
  onBrowseInput,
  onBrowseOutput,
}: ConvertFormFieldsProps): JSX.Element {
  return (
    <>
      <div>
        <label>
          Input file
          <input
            type="text"
            value={form.inputPath}
            disabled={disabled}
            aria-invalid={invalidField === "input_path"}
            onChange={(event) => {
              onEdit({ inputPath: event.target.value });
            }}
          />
        </label>
        <button type="button" disabled={disabled} onClick={onBrowseInput}>
          Browse input file
        </button>
      </div>
      <div>
        <label>
          Output file
          <input
            type="text"
            value={form.outputPath}
            disabled={disabled}
            aria-invalid={invalidField === "output_path"}
            onChange={(event) => {
              onEdit({ outputPath: event.target.value });
            }}
          />
        </label>
        <button type="button" disabled={disabled} onClick={onBrowseOutput}>
          Browse output file
        </button>
      </div>
    </>
  );
}

/**
 * The output format radios, CSV profile, and explode-splits checkbox. The CSV-only
 * controls are disabled for format QIF.
 *
 * @param props The component properties.
 * @returns The rendered output options.
 */
function OutputOptions({
  form,
  disabled,
  onEdit,
}: ConvertFormFieldsProps): JSX.Element {
  const csvOnlyDisabled = disabled || form.outputFormat === "qif";
  return (
    <fieldset disabled={disabled}>
      <legend>Output format</legend>
      {OUTPUT_FORMATS.map((format) => (
        <label key={format}>
          <input
            type="radio"
            name="output-format"
            value={format}
            checked={form.outputFormat === format}
            onChange={() => {
              onEdit({ outputFormat: format });
            }}
          />
          {format.toUpperCase()}
        </label>
      ))}
      <SelectField
        label="CSV profile"
        value={form.csvProfile}
        options={CSV_PROFILES}
        disabled={csvOnlyDisabled}
        onChange={(csvProfile) => {
          onEdit({ csvProfile });
        }}
      />
      <label>
        <input
          type="checkbox"
          checked={form.explodeSplits}
          disabled={csvOnlyDisabled}
          onChange={(event) => {
            onEdit({ explodeSplits: event.target.checked });
          }}
        />
        Explode splits (CSV only)
      </label>
    </fieldset>
  );
}

/**
 * The payee filter and date range controls.
 *
 * @param props The component properties.
 * @returns The rendered filters.
 */
function FilterOptions({
  form,
  disabled,
  onEdit,
}: ConvertFormFieldsProps): JSX.Element {
  return (
    <fieldset disabled={disabled}>
      <legend>Filters</legend>
      <label>
        Payee filters (comma or newline separated):
        <textarea
          value={form.payeeText}
          onChange={(event) => {
            onEdit({ payeeText: event.target.value });
          }}
        />
      </label>
      <SelectField
        label="Match mode"
        value={form.matchMode}
        options={MATCH_MODES}
        disabled={disabled}
        onChange={(matchMode) => {
          onEdit({ matchMode });
        }}
      />
      <label>
        <input
          type="checkbox"
          checked={form.caseSensitive}
          onChange={(event) => {
            onEdit({ caseSensitive: event.target.checked });
          }}
        />
        Case sensitive
      </label>
      <SelectField
        label="Combine"
        value={form.combineMode}
        options={COMBINE_MODES}
        disabled={disabled}
        onChange={(combineMode) => {
          onEdit({ combineMode });
        }}
      />
      <label>
        Date from
        <input
          type="text"
          value={form.dateFrom}
          onChange={(event) => {
            onEdit({ dateFrom: event.target.value });
          }}
        />
      </label>
      <label>
        Date to
        <input
          type="text"
          value={form.dateTo}
          onChange={(event) => {
            onEdit({ dateTo: event.target.value });
          }}
        />
      </label>
      <span>{DATE_HINT}</span>
    </fieldset>
  );
}

/**
 * The Convert form: paths, output options, and filters. All state lives in the parent.
 *
 * @param props The component properties.
 * @returns The rendered form fields.
 */
export function ConvertFormFields(props: ConvertFormFieldsProps): JSX.Element {
  return (
    <>
      <PathFields {...props} />
      <OutputOptions {...props} />
      <FilterOptions {...props} />
    </>
  );
}
