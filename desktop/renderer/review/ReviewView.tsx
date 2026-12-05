import { useCallback, useEffect, useReducer, type JSX } from "react";

import { SPLIT_MODES, type SplitMode } from "../../shared/protocol/v1-review";
import { callMethod, useMergeApi, useMergeStatus } from "../merge/mergeApi";
import { TaskStatusBar } from "../merge/TaskStatusBar";
import { createActionRunner, useSidecarTask } from "../merge/useSidecarTask";
import {
  approvedSummaryLine,
  buildSummaryLine,
  splitModeLabel,
} from "./reviewFormat";
import { initialReviewViewState, reviewReducer } from "./reviewReducer";
import { ReviewRow } from "./ReviewRow";

/** The split mode shown before the first list result arrives (the setting default). */
const DEFAULT_SPLIT_MODE: SplitMode = "per_category_tag";

/**
 * Return the split mode whose value equals `value`, or null for any other text.
 *
 * @param value The selected option value.
 * @returns The split mode, or null.
 */
function splitModeOf(value: string): SplitMode | null {
  return SPLIT_MODES.find((mode) => mode === value) ?? null;
}

/**
 * The split review view (SB28): the split-mode selector, Build splits with task progress
 * and Cancel, Approve all unflagged, and one row per built transaction in the order the
 * sidecar lists them (flagged, then pending, then approved). It reads the sidecar status
 * through the shared Merge port, so it registers no status listener of its own.
 *
 * @returns The view.
 */
export function ReviewView(): JSX.Element {
  const api = useMergeApi();
  const sidecar = useMergeStatus();
  const task = useSidecarTask();
  const [state, dispatch] = useReducer(reviewReducer, initialReviewViewState);

  // Re-request the review rows; a result is handed to the reducer, an error is shown.
  const refreshRows = useCallback(async (): Promise<void> => {
    const outcome = await callMethod(api, "review.rows.list", {});
    if (outcome.ok) {
      dispatch({ type: "listLoaded", result: outcome.result });
    } else {
      dispatch({ type: "failed", error: outcome.error });
    }
  }, [api]);

  // Load the rows once the sidecar is ready (on mount when it already is).
  useEffect(() => {
    if (sidecar === "ready") {
      void refreshRows();
    }
  }, [sidecar, refreshRows]);

  const { runAction, callOrFail, runTask, cancel } = createActionRunner(
    api,
    task,
    dispatch,
    refreshRows,
  );

  // Run the build task, report its counts, and reload the rows however it ended: a
  // cancelled or failed build keeps the transactions it already committed.
  const runBuild = async (): Promise<void> => {
    const result = await runTask("review.splits.build", {});
    if (result !== null) {
      dispatch({ type: "statusReported", line: buildSummaryLine(result) });
    }
    await refreshRows();
  };

  const build = (): void => {
    runAction(runBuild);
  };

  const changeSplitMode = (value: string): void => {
    const mode = splitModeOf(value);
    if (mode === null) {
      return;
    }
    runAction(async () => {
      const result = await callOrFail("review.settings.set_split_mode", {
        split_mode: mode,
      });
      if (result !== null) {
        dispatch({ type: "splitModeSet", splitMode: result.split_mode });
        await runBuild();
      }
    });
  };

  const approveUnflagged = (): void => {
    runAction(async () => {
      const result = await callOrFail("review.rows.approve_unflagged", {});
      if (result !== null) {
        dispatch({
          type: "statusReported",
          line: approvedSummaryLine(result.approved_count),
        });
        await refreshRows();
      }
    });
  };

  const approve = (transactionKey: string): void => {
    runAction(async () => {
      const result = await callOrFail("review.rows.approve", {
        transaction_key: transactionKey,
      });
      if (result !== null) {
        dispatch({ type: "rowUpdated", row: result.row });
      }
    });
  };

  const setCategory = (
    transactionKey: string,
    itemKey: string,
    category: string,
  ): void => {
    runAction(async () => {
      const result = await callOrFail("review.items.set_category", {
        transaction_key: transactionKey,
        item_key: itemKey,
        category,
      });
      if (result !== null) {
        dispatch({ type: "rowUpdated", row: result.row });
      }
    });
  };

  const setTag = (
    transactionKey: string,
    position: number,
    tag: string,
  ): void => {
    runAction(async () => {
      const result = await callOrFail("review.splits.set_tag", {
        transaction_key: transactionKey,
        position,
        tag,
      });
      if (result !== null) {
        dispatch({ type: "rowUpdated", row: result.row });
      }
    });
  };

  const idle = !state.running && sidecar === "ready";

  // The region is named "Split review" because the Orders view already owns a region named
  // "Review" on the same page, and landmark names must be unique.
  return (
    <section aria-label="Split review">
      <label>
        Split mode
        <select
          value={state.splitMode ?? DEFAULT_SPLIT_MODE}
          disabled={!idle}
          onChange={(event) => {
            changeSplitMode(event.target.value);
          }}
        >
          {SPLIT_MODES.map((mode) => (
            <option key={mode} value={mode}>
              {splitModeLabel(mode)}
            </option>
          ))}
        </select>
      </label>
      <button type="button" disabled={!idle} onClick={build}>
        Build splits
      </button>
      <button type="button" disabled={!idle} onClick={approveUnflagged}>
        Approve all unflagged
      </button>
      {state.rows.length === 0 ? (
        <p>No built transactions.</p>
      ) : (
        <ul aria-label="Review rows">
          {state.rows.map((row) => (
            <ReviewRow
              key={row.transaction_key}
              row={row}
              expanded={state.expanded.has(row.transaction_key)}
              disabled={!idle}
              onToggle={(transactionKey) => {
                dispatch({ type: "rowToggled", transactionKey });
              }}
              onApprove={approve}
              onSetCategory={setCategory}
              onSetTag={setTag}
            />
          ))}
        </ul>
      )}
      <TaskStatusBar
        label="Review status"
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
