import Ajv2020 from "ajv/dist/2020";

import commonSchema from "../../../../contracts/sidecar-protocol/v1/common.schema.json";
import envelopeSchema from "../../../../contracts/sidecar-protocol/v1/envelope.schema.json";
import errorsSchema from "../../../../contracts/sidecar-protocol/v1/errors.schema.json";
import convertRunSchema from "../../../../contracts/sidecar-protocol/v1/methods/convert.run.schema.json";
import { buildConvertParams } from "../../../../desktop/renderer/convert/convertParams";
import {
  COMBINE_MODES,
  CSV_PROFILES,
  DEFAULT_FORM,
  MATCH_MODES,
  OUTPUT_FORMATS,
  type ConvertForm,
} from "../../../../desktop/renderer/convert/convertTypes";

// The schemas are read through the Jest module system; nothing is written.
const baseUri = "https://quicken-helper.invalid/contracts/sidecar-protocol/v1/";
const paramsRef = `${baseUri}methods/convert.run.schema.json#/$defs/params`;
const requestRef = `${baseUri}methods/convert.run.schema.json#/$defs/request`;

/** Build one Ajv instance that holds the schemas `convert.run` refers to. */
function createAjv(): Ajv2020 {
  const ajv = new Ajv2020({
    strict: true,
    allowUnionTypes: true,
    strictTypes: false,
    strictRequired: false,
  });
  ajv.addSchema(commonSchema);
  ajv.addSchema(errorsSchema);
  ajv.addSchema(envelopeSchema);
  ajv.addSchema(convertRunSchema);
  return ajv;
}

/** Return the Ajv error text of `value` against `ref`, or an empty string when valid. */
function errorsOf(ajv: Ajv2020, ref: string, value: unknown): string {
  const validate = ajv.getSchema(ref);
  if (validate === undefined) {
    return `no schema at ${ref}`;
  }
  return validate(value) ? "" : ajv.errorsText(validate.errors);
}

/** The enums of the `convert.run` params properties that the form offers. */
const schemaProperties = convertRunSchema.$defs.params.properties;

const filled: ConvertForm = {
  ...DEFAULT_FORM,
  inputPath: "C:\\data\\in.qif",
  outputPath: "C:\\data\\out.csv",
  payeeText: "a, b",
  dateFrom: "2020-01-01",
  dateTo: "2020-12-31",
};

describe("convert.run request contract", () => {
  const ajv = createAjv();

  test.each(OUTPUT_FORMATS)(
    "validates params for output format %s",
    (format) => {
      // Arrange
      const params = buildConvertParams({ ...filled, outputFormat: format });

      // Act
      const errors = errorsOf(ajv, paramsRef, params);

      // Assert
      expect(errors).toBe("");
    },
  );

  test.each(CSV_PROFILES)("validates params for CSV profile %s", (profile) => {
    const params = buildConvertParams({ ...filled, csvProfile: profile });
    expect(errorsOf(ajv, paramsRef, params)).toBe("");
  });

  test.each(MATCH_MODES)("validates params for match mode %s", (mode) => {
    const params = buildConvertParams({ ...filled, matchMode: mode });
    expect(errorsOf(ajv, paramsRef, params)).toBe("");
  });

  test.each(COMBINE_MODES)("validates params for combine mode %s", (mode) => {
    const params = buildConvertParams({ ...filled, combineMode: mode });
    expect(errorsOf(ajv, paramsRef, params)).toBe("");
  });

  it("validates a QIF request with the CSV-only options still present", () => {
    const params = buildConvertParams({
      ...filled,
      outputFormat: "qif",
      outputPath: "C:\\data\\out.qif",
      explodeSplits: true,
    });
    expect(errorsOf(ajv, paramsRef, params)).toBe("");
  });

  it("validates a request that carries overwrite true", () => {
    const params = buildConvertParams(filled, true);
    expect(params.overwrite).toBe(true);
    expect(errorsOf(ajv, paramsRef, params)).toBe("");
  });

  it("validates the whole JSON-RPC request envelope", () => {
    const request = {
      jsonrpc: "2.0",
      id: 1,
      method: "convert.run",
      params: buildConvertParams(filled),
    };
    expect(errorsOf(ajv, requestRef, request)).toBe("");
  });

  it("rejects a params object with an unknown property", () => {
    const params = { ...buildConvertParams(filled), emit: "csv" };
    expect(errorsOf(ajv, paramsRef, params)).not.toBe("");
  });
});

describe("option constants", () => {
  it("equal the schema enums", () => {
    expect([...OUTPUT_FORMATS]).toEqual(schemaProperties.output_format.enum);
    expect([...CSV_PROFILES]).toEqual(schemaProperties.csv_profile.enum);
    expect([...MATCH_MODES]).toEqual(schemaProperties.payee_match_mode.enum);
    expect([...COMBINE_MODES]).toEqual(schemaProperties.payee_combine.enum);
  });
});
