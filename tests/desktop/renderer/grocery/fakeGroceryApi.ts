import type {
  GroceryApi,
  GroceryOutcome,
  GroceryServiceStatus,
  GroceryTaskFinished,
} from "../../../../desktop/renderer/grocery/groceryApi";
import type {
  GroceryAnalysisRunParams,
  GroceryCorrectParams,
  GroceryCorrectResult,
  GroceryDateRange,
  GroceryListsResult,
  GroceryOverridesResult,
  GroceryReportResult,
} from "../../../../desktop/shared/protocol/v1-grocery";
import { CORRECTION, LISTS, OVERRIDES, REPORT } from "./groceryFixtures";

/**
 * A fake grocery port with manual task and status emitters. Each request is a Jest mock
 * that resolves with the synthetic fixture of its method; the analysis resolves with the
 * task id `task-1`.
 */
export class FakeGroceryApi implements GroceryApi {
  status: GroceryServiceStatus = "ready";
  readonly taskListeners = new Set<(finished: GroceryTaskFinished) => void>();
  readonly statusListeners = new Set<(status: GroceryServiceStatus) => void>();
  readonly runAnalysis = jest.fn<
    Promise<GroceryOutcome<string>>,
    [GroceryAnalysisRunParams]
  >(() => Promise.resolve({ ok: true, result: "task-1" }));
  readonly getReport = jest.fn<
    Promise<GroceryOutcome<GroceryReportResult>>,
    [GroceryDateRange]
  >(() => Promise.resolve({ ok: true, result: REPORT }));
  readonly getLists = jest.fn<Promise<GroceryOutcome<GroceryListsResult>>, []>(
    () => Promise.resolve({ ok: true, result: LISTS }),
  );
  readonly correct = jest.fn<
    Promise<GroceryOutcome<GroceryCorrectResult>>,
    [GroceryCorrectParams]
  >(() => Promise.resolve({ ok: true, result: CORRECTION }));
  readonly getOverrideStatus = jest.fn<
    Promise<GroceryOutcome<GroceryOverridesResult>>,
    []
  >(() => Promise.resolve({ ok: true, result: OVERRIDES }));
  readonly getStatus = jest.fn<Promise<GroceryServiceStatus>, []>(() =>
    Promise.resolve(this.status),
  );

  readonly onTaskFinished = (
    listener: (finished: GroceryTaskFinished) => void,
  ): (() => void) => {
    this.taskListeners.add(listener);
    return () => {
      this.taskListeners.delete(listener);
    };
  };

  readonly onStatusChange = (
    listener: (status: GroceryServiceStatus) => void,
  ): (() => void) => {
    this.statusListeners.add(listener);
    return () => {
      this.statusListeners.delete(listener);
    };
  };

  /** Deliver the end of a task to every registered listener. */
  finish(finished: GroceryTaskFinished): void {
    for (const listener of [...this.taskListeners]) {
      listener(finished);
    }
  }

  /** Deliver a status to every registered listener. */
  emitStatus(status: GroceryServiceStatus): void {
    for (const listener of [...this.statusListeners]) {
      listener(status);
    }
  }
}
