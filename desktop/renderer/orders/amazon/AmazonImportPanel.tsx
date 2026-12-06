import { useReducer, type JSX } from "react";

import { useMergeApi } from "../../merge/mergeApi";
import { TaskStatusBar } from "../../merge/TaskStatusBar";
import { useSidecarTask } from "../../merge/useSidecarTask";
import { chooseAmazonExport, parseAmazonImportResult } from "./amazonImportApi";
import {
  amazonImportReducer,
  initialAmazonImportState,
} from "./amazonImportState";

/** Properties of AmazonImportPanel; the shape of an order source panel's properties. */
export interface AmazonImportPanelProps {
  /** Called after an import ends, so the Orders view refreshes its list. */
  readonly onImported: () => void;
}

/**
 * The Amazon import panel of the Orders view (E14): select an export ZIP, start
 * `orders.amazon.import`, show progress with Cancel, and show the result counts, flags,
 * ignored files, and unrecognized columns, or the error with its file, column, and row.
 * After a cancel or failure the panel states that orders already saved remain and that
 * importing the same export again completes the import, and the Orders view refreshes,
 * because each order is saved in its own transaction (PD-11).
 *
 * @param props The panel properties.
 * @returns The panel.
 */
export function AmazonImportPanel({
  onImported,
}: AmazonImportPanelProps): JSX.Element {
  const api = useMergeApi();
  const task = useSidecarTask();
  const [state, dispatch] = useReducer(
    amazonImportReducer,
    initialAmazonImportState,
  );

  const importExport = (): void => {
    const run = async (): Promise<void> => {
      const path = await chooseAmazonExport(api);
      if (path === null) {
        return;
      }
      dispatch({ type: "started" });
      const outcome = await task.start("orders.amazon.import", { path });
      if (outcome.outcome === "succeeded") {
        const summary = parseAmazonImportResult(outcome.result);
        dispatch(
          summary === null
            ? { type: "unreadableResult" }
            : { type: "succeeded", summary },
        );
      } else {
        dispatch({ type: "failed", error: outcome.error });
      }
      // Every outcome may have saved orders, so the Orders view refreshes its list.
      onImported();
    };
    void run();
  };

  const cancel = (): void => {
    const request = async (): Promise<void> => {
      const error = await task.cancel();
      if (error !== null) {
        dispatch({ type: "cancelFailed", error });
      }
    };
    void request();
  };

  return (
    <section aria-label="Amazon import">
      <button
        type="button"
        disabled={task.state.running}
        onClick={importExport}
      >
        Import Amazon export
      </button>
      <TaskStatusBar
        label="Amazon import status"
        statusLines={state.statusLines}
        alert={state.alert}
        running={task.state.running}
        fraction={task.state.fraction}
        message={task.state.message}
        onCancel={cancel}
      />
    </section>
  );
}
