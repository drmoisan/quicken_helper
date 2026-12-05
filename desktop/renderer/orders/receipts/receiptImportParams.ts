/**
 * Pure construction of the `orders.receipts.import` params (spec `### Renderer panels`): text
 * params from the text area, `pdf_base64` params from a chosen file, and the optional
 * `merchant` and `purchase_date` fields. A file above the PDF cap is rejected before it is
 * read.
 */
import type { ReceiptImportParams } from "../../../shared/protocol/v1-methods";

/** The decoded PDF cap of the sidecar: 8 MiB (spec limits table). */
export const RECEIPT_PDF_MAX_BYTES = 8_388_608;

/** The bytes per `String.fromCharCode` call when the file is encoded. */
const ENCODE_CHUNK = 32_768;

/** The optional fields as typed into the panel. */
export interface ReceiptFields {
  readonly merchant: string;
  readonly purchaseDate: string;
}

/** The part of the `File` interface the panel reads. */
export interface ReceiptFile {
  readonly size: number;
  arrayBuffer(): Promise<ArrayBuffer>;
}

/** The params of a chosen file, or the reason they could not be built. */
export type FileParamsOutcome =
  | { readonly ok: true; readonly params: ReceiptImportParams }
  | { readonly ok: false; readonly reason: "too_large" };

/**
 * Return the optional fields that are not empty, trimmed.
 *
 * @param fields The fields as typed.
 * @returns `merchant` and `purchase_date` when each is not empty.
 */
function optionalFields(
  fields: ReceiptFields,
): Pick<ReceiptImportParams, "merchant" | "purchase_date"> {
  const merchant = fields.merchant.trim();
  const purchaseDate = fields.purchaseDate.trim();
  return {
    ...(merchant === "" ? {} : { merchant }),
    ...(purchaseDate === "" ? {} : { purchase_date: purchaseDate }),
  };
}

/**
 * Return the params of pasted receipt text.
 *
 * @param text The text area content.
 * @param fields The optional fields.
 * @returns The `{kind: "text"}` params.
 */
export function textParams(
  text: string,
  fields: ReceiptFields,
): ReceiptImportParams {
  return { source: { kind: "text", text }, ...optionalFields(fields) };
}

/**
 * Return the standard base64 encoding of `bytes`.
 *
 * @param bytes The file content.
 * @returns The base64 text.
 */
export function encodeBase64(bytes: Uint8Array): string {
  let binary = "";
  // Encode in chunks so no call receives more arguments than the engine allows.
  for (let start = 0; start < bytes.length; start += ENCODE_CHUNK) {
    binary += String.fromCharCode(
      ...bytes.subarray(start, start + ENCODE_CHUNK),
    );
  }
  return btoa(binary);
}

/**
 * Return the params of a chosen PDF file. A file above the cap is rejected before
 * `arrayBuffer` is called.
 *
 * @param file The chosen file.
 * @param fields The optional fields.
 * @returns The `{kind: "pdf_base64"}` params, or the `too_large` reason.
 */
export async function fileParams(
  file: ReceiptFile,
  fields: ReceiptFields,
): Promise<FileParamsOutcome> {
  if (file.size > RECEIPT_PDF_MAX_BYTES) {
    return { ok: false, reason: "too_large" };
  }
  const data = encodeBase64(new Uint8Array(await file.arrayBuffer()));
  return {
    ok: true,
    params: { source: { kind: "pdf_base64", data }, ...optionalFields(fields) },
  };
}
