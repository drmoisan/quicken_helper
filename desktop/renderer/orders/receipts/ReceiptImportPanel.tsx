import { useReducer, useState, type JSX } from "react";

import type { ReceiptImportParams } from "../../../shared/protocol/v1-methods";
import { useSidecarTask } from "../../merge/useSidecarTask";
import {
  fileParams,
  textParams,
  type ReceiptFields,
  type ReceiptFile,
} from "./receiptImportParams";
import {
  initialReceiptState,
  readReceiptResult,
  reduceReceiptImport,
  type ReceiptImportResult,
  type ReceiptLine,
  type ReceiptNotImported,
} from "./receiptImportState";

/** The order source id of the receipt import panel. */
export const RECEIPT_SOURCE_ID = "receipt";

/** The display label of the receipt import panel. */
export const RECEIPT_SOURCE_LABEL = "Receipt";

/**
 * Properties of the receipt panel; structurally equal to `OrderSourcePanelProps` of
 * `sources.ts`, declared here so this file does not import the registry that imports it.
 */
export interface ReceiptImportPanelProps {
  readonly onImported: () => void;
}

/** Properties of the numbered line list. */
interface LineListProps {
  readonly lines: readonly ReceiptLine[];
}

/**
 * The numbered receipt lines, each with its kind.
 *
 * @param props The lines.
 * @returns The list.
 */
function LineList({ lines }: LineListProps): JSX.Element {
  return (
    <ol aria-label="Receipt lines">
      {lines.map((line) => (
        <li key={line.number}>
          {`${String(line.number)}: ${line.text} (${line.kind})`}
        </li>
      ))}
    </ol>
  );
}

/** Properties of the not-imported view. */
interface NotImportedViewProps {
  readonly result: ReceiptImportResult;
  readonly report: ReceiptNotImported;
}

/**
 * The not-imported view: the reason, each flag, the stated amounts, and every line.
 *
 * @param props The narrowed result and its not-imported report.
 * @returns The view.
 */
function NotImportedView({
  result,
  report,
}: NotImportedViewProps): JSX.Element {
  const { stated } = report;
  return (
    <>
      <p>{`Receipt not imported: ${report.reason}.`}</p>
      <ul aria-label="Receipt flags">
        {report.flags.map((flag) => (
          <li key={flag}>{flag}</li>
        ))}
      </ul>
      <p>
        {stated.length === 0
          ? "No stated amounts."
          : `Stated amounts: ${stated.map(([name, amount]) => `${name} ${amount}`).join(", ")}.`}
      </p>
      <LineList lines={result.lines} />
    </>
  );
}

/**
 * The receipt import panel: a text area, a PDF file input read through the `File`
 * interface, the optional merchant and purchase date fields, and `Import`. The panel opens
 * no dialog; a file is chosen with the file input only.
 *
 * @param props The order source panel properties.
 * @returns The panel region.
 */
export function ReceiptImportPanel({
  onImported,
}: ReceiptImportPanelProps): JSX.Element {
  const task = useSidecarTask();
  const [state, dispatch] = useReducer(
    reduceReceiptImport,
    initialReceiptState,
  );
  const [text, setText] = useState("");
  const [file, setFile] = useState<ReceiptFile | null>(null);
  const [merchant, setMerchant] = useState("");
  const [purchaseDate, setPurchaseDate] = useState("");

  const running = state.state === "running";
  const canImport = !running && (file !== null || text !== "");

  // Build the params (a chosen file wins over the text), run the task, and report a
  // stored receipt to the Orders view.
  const importReceipt = async (): Promise<void> => {
    dispatch({ type: "started" });
    const fields: ReceiptFields = { merchant, purchaseDate };
    let params: ReceiptImportParams = textParams(text, fields);
    if (file !== null) {
      const built = await fileParams(file, fields);
      if (!built.ok) {
        dispatch({ type: "rejected", reason: built.reason });
        return;
      }
      params = built.params;
    }
    const outcome = await task.start("orders.receipts.import", params);
    if (outcome.outcome !== "succeeded") {
      dispatch({ type: "failed", error: outcome.error });
      return;
    }
    dispatch({ type: "succeeded", result: outcome.result });
    if (readReceiptResult(outcome.result)?.status === "imported") {
      onImported();
    }
  };

  return (
    <section aria-label={RECEIPT_SOURCE_LABEL}>
      <h3>{RECEIPT_SOURCE_LABEL}</h3>
      <label>
        Receipt text
        <textarea
          value={text}
          onChange={(event) => {
            setText(event.target.value);
          }}
        />
      </label>
      <label>
        Receipt PDF
        <input
          type="file"
          accept="application/pdf"
          onChange={(event) => {
            setFile(event.currentTarget.files?.item(0) ?? null);
          }}
        />
      </label>
      <label>
        Merchant
        <input
          type="text"
          value={merchant}
          onChange={(event) => {
            setMerchant(event.target.value);
          }}
        />
      </label>
      <label>
        Purchase date
        <input
          type="date"
          value={purchaseDate}
          onChange={(event) => {
            setPurchaseDate(event.target.value);
          }}
        />
      </label>
      <button
        type="button"
        disabled={!canImport}
        onClick={() => {
          void importReceipt();
        }}
      >
        Import
      </button>
      {state.state === "running" ? <p>Importing the receipt.</p> : null}
      {state.state === "imported" ? (
        <>
          <p>{`Receipt imported: ${state.result.orderIdentifier ?? "no identifier"}.`}</p>
          <LineList lines={state.result.lines} />
        </>
      ) : null}
      {state.state === "not_imported" ? (
        <NotImportedView result={state.result} report={state.report} />
      ) : null}
      {state.state === "failed" ? (
        <p role="alert">{`The receipt could not be imported: ${state.reason}.`}</p>
      ) : null}
    </section>
  );
}
