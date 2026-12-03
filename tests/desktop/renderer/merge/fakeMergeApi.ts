import type {
  InvokeOutcome,
  OpenFileOptions,
  ProtocolNotification,
  SaveFileOptions,
} from "../../../../desktop/shared/ipc/bridge-api";
import type { RendererMethod } from "../../../../desktop/shared/ipc/channels";
import type {
  BankTransaction,
  ExcelTransaction,
  TaskError,
} from "../../../../desktop/shared/protocol/v1-methods";
import { act, fireEvent, render, screen } from "@testing-library/react";
import { createElement, type ReactElement } from "react";

import { flushPromises } from "../../support/fake-scheduler";
import type { StatusSnapshot } from "../../../../desktop/renderer/api/sidecar-status-store";
import {
  MergeApiProvider,
  type MergeApi,
} from "../../../../desktop/renderer/merge/mergeApi";
import { TransactionMatchView } from "../../../../desktop/renderer/merge/TransactionMatchView";

/** One recorded `invoke` call. */
export interface RecordedCall {
  readonly method: RendererMethod;
  readonly params: unknown;
}

/** The terminal state a scripted task reports through `task.finished`. */
export type ScriptedFinish =
  | {
      readonly outcome: "succeeded";
      readonly result: Readonly<Record<string, unknown>>;
    }
  | { readonly outcome: "failed" | "cancelled"; readonly error: TaskError };

/** Options of a scripted long-running task. */
export interface ScriptedTask {
  /** The task id the `invoke` response carries; defaults to `task-<n>`. */
  readonly taskId?: string;
  /** Progress notifications emitted before the response resolves. */
  readonly progress?: readonly {
    readonly fraction: number | null;
    readonly message: string;
  }[];
  /** A finish notification emitted before the response resolves. */
  readonly finish?: ScriptedFinish;
}

type Reply =
  | { readonly kind: "outcome"; readonly outcome: InvokeOutcome<unknown> }
  | { readonly kind: "reject"; readonly error: Error }
  | {
      readonly kind: "task";
      readonly taskId: string;
      readonly script: ScriptedTask;
    };

/** Options of createFakeMergeApi. */
export interface FakeMergeApiOptions {
  /** When true, `onNotification` returns nothing (MD18). */
  readonly returnsNoUnsubscribe?: boolean;
  /** The initial status snapshot; defaults to a ready sidecar. */
  readonly status?: StatusSnapshot | null;
}

/** A recording, scriptable MergeApi for one test. */
export interface FakeMergeApi extends MergeApi {
  /** Every `invoke` call in order. */
  readonly calls: RecordedCall[];
  /** The order of `subscribe`, `invoke:<method>`, and `unsubscribe` events. */
  readonly events: string[];
  /** The options of every `openFile` call. */
  readonly openCalls: OpenFileOptions[];
  /** The options of every `saveFile` call. */
  readonly saveCalls: SaveFileOptions[];
  /** The number of unsubscribe calls. */
  unsubscribeCount(): number;
  /** The number of notification listeners currently registered. */
  listenerCount(): number;
  /** The params of every call of `method`. */
  paramsOf(method: RendererMethod): unknown[];
  /** Queue a successful direct result for the next call of `method`. */
  respond(method: RendererMethod, result: unknown): void;
  /** Queue a D4 error outcome for the next call of `method`. */
  fail(method: RendererMethod, error: TaskError): void;
  /** Queue a rejected promise for the next call of `method`. */
  reject(method: RendererMethod, error: Error): void;
  /** Queue a long-running task for the next call of `method`; returns its task id. */
  task(method: RendererMethod, script?: ScriptedTask): string;
  /** Deliver a notification to every listener. */
  emit(notification: ProtocolNotification): void;
  /** Deliver `task.progress` for `taskId`. */
  progress(taskId: string, fraction: number | null, message: string): void;
  /** Deliver `task.finished` for `taskId`. */
  finish(taskId: string, finish: ScriptedFinish): void;
  /** Publish a new status snapshot. */
  setStatus(status: StatusSnapshot | null): void;
  /** Queue the result of the next `openFile` call. */
  queueOpen(result: readonly string[] | null): void;
  /** Queue the result of the next `saveFile` call. */
  queueSave(result: string | null): void;
}

/** A ready sidecar status. */
export const readyStatus: StatusSnapshot = {
  state: "ready",
  protocolVersion: "1.0",
  sidecarVersion: "0.1.0",
};

/**
 * Create a fake port. Unscripted `invoke` calls reject, so a test that forgets a script
 * fails visibly; unscripted dialogs resolve null.
 *
 * @param options Fake options.
 * @returns The fake.
 */
export function createFakeMergeApi(
  options: FakeMergeApiOptions = {},
): FakeMergeApi {
  const replies = new Map<RendererMethod, Reply[]>();
  const listeners = new Set<(notification: ProtocolNotification) => void>();
  const statusListeners = new Set<() => void>();
  const openResults: (readonly string[] | null)[] = [];
  const saveResults: (string | null)[] = [];
  const calls: RecordedCall[] = [];
  const events: string[] = [];
  const openCalls: OpenFileOptions[] = [];
  const saveCalls: SaveFileOptions[] = [];
  let snapshot: StatusSnapshot | null =
    options.status === undefined ? readyStatus : options.status;
  let unsubscribes = 0;
  let taskCounter = 0;

  const enqueue = (method: RendererMethod, reply: Reply): void => {
    const queue = replies.get(method) ?? [];
    queue.push(reply);
    replies.set(method, queue);
  };

  const emit = (notification: ProtocolNotification): void => {
    for (const listener of [...listeners]) {
      listener(notification);
    }
  };

  const finish = (taskId: string, done: ScriptedFinish): void => {
    emit({ method: "task.finished", params: { task_id: taskId, ...done } });
  };

  const progress = (
    taskId: string,
    fraction: number | null,
    message: string,
  ): void => {
    emit({
      method: "task.progress",
      params: { task_id: taskId, fraction, message },
    });
  };

  return {
    calls,
    events,
    openCalls,
    saveCalls,
    status: {
      subscribe: (onChange) => {
        statusListeners.add(onChange);
        return () => {
          statusListeners.delete(onChange);
        };
      },
      getSnapshot: () => snapshot,
    },
    invoke(method, params) {
      calls.push({ method, params });
      events.push(`invoke:${method}`);
      const reply = replies.get(method)?.shift();
      if (reply === undefined) {
        return Promise.reject(new Error(`unscripted call ${method}`));
      }
      if (reply.kind === "reject") {
        return Promise.reject(reply.error);
      }
      if (reply.kind === "outcome") {
        return Promise.resolve(reply.outcome);
      }
      for (const step of reply.script.progress ?? []) {
        progress(reply.taskId, step.fraction, step.message);
      }
      if (reply.script.finish !== undefined) {
        finish(reply.taskId, reply.script.finish);
      }
      return Promise.resolve({ ok: true, result: { task_id: reply.taskId } });
    },
    onNotification(listener) {
      listeners.add(listener);
      events.push("subscribe");
      if (options.returnsNoUnsubscribe === true) {
        return undefined;
      }
      return () => {
        unsubscribes += 1;
        events.push("unsubscribe");
        listeners.delete(listener);
      };
    },
    openFile(dialogOptions) {
      openCalls.push(dialogOptions);
      return Promise.resolve(openResults.shift() ?? null);
    },
    saveFile(dialogOptions) {
      saveCalls.push(dialogOptions);
      return Promise.resolve(saveResults.shift() ?? null);
    },
    unsubscribeCount: () => unsubscribes,
    listenerCount: () => listeners.size,
    paramsOf: (method) =>
      calls.filter((call) => call.method === method).map((call) => call.params),
    respond: (method, result) => {
      enqueue(method, { kind: "outcome", outcome: { ok: true, result } });
    },
    fail: (method, error) => {
      enqueue(method, { kind: "outcome", outcome: { ok: false, error } });
    },
    reject: (method, error) => {
      enqueue(method, { kind: "reject", error });
    },
    task: (method, script = {}) => {
      taskCounter += 1;
      const taskId = script.taskId ?? `task-${String(taskCounter)}`;
      enqueue(method, { kind: "task", taskId, script });
      return taskId;
    },
    emit,
    progress,
    finish,
    setStatus: (next) => {
      snapshot = next;
      for (const onChange of [...statusListeners]) {
        onChange();
      }
    },
    queueOpen: (result) => {
      openResults.push(result);
    },
    queueSave: (result) => {
      saveResults.push(result);
    },
  };
}

/** Render `element` inside a MergeApiProvider for `api`. */
export function renderWithApi(
  api: MergeApi,
  element: ReactElement,
): ReturnType<typeof render> {
  return render(createElement(MergeApiProvider, { api }, element));
}

/** Let pending promise callbacks and the React updates they cause run. */
export async function settle(): Promise<void> {
  await act(flushPromises);
}

/** Click the button with accessible name `name` and let the action settle. */
export async function clickButton(name: string): Promise<void> {
  fireEvent.click(screen.getByRole("button", { name }));
  await settle();
}

/** The text of every paragraph in the region named `name`, in order. */
export function regionLines(name: string): string[] {
  return Array.from(
    screen.getByRole("region", { name }).querySelectorAll("p"),
    (paragraph) => paragraph.textContent,
  );
}

/** The cell texts of every body row of the table named `caption`. */
export function tableRows(caption: string): string[][] {
  const table = screen.getByRole("table", { name: caption });
  return Array.from(table.querySelectorAll<HTMLElement>("tbody tr"), (row) =>
    Array.from(row.querySelectorAll("td"), (cell) => cell.textContent),
  );
}

/** Click body row `position` of the table named `caption`. */
export function selectRow(caption: string, position: number): void {
  const table = screen.getByRole("table", { name: caption });
  fireEvent.click(
    rowAt(
      Array.from(table.querySelectorAll<HTMLElement>("tbody tr")),
      position,
    ),
  );
}

/**
 * Return element `position` of `elements`, failing the test when it is missing.
 *
 * @param elements The queried elements.
 * @param position The zero-based position.
 * @returns The element.
 */
export function rowAt(
  elements: readonly HTMLElement[],
  position: number,
): HTMLElement {
  const element = elements.at(position);
  if (element === undefined) {
    throw new Error(`No element at position ${String(position)}.`);
  }
  return element;
}

/** Build a bank row with defaults; `overrides` replaces any field. */
export function bankRow(
  index: number,
  overrides: Partial<BankTransaction> = {},
): BankTransaction {
  return {
    index,
    date: "2024-01-10",
    amount: "-30.00",
    payee: "Grocer Mart",
    memo: "",
    category: "Food",
    account: "Checking",
    checknum: "",
    cleared: "*",
    splits: [],
    split_count: 0,
    paired_index: null,
    ...overrides,
  };
}

/** Build an Excel row with defaults; `overrides` replaces any field. */
export function excelRow(
  index: number,
  overrides: Partial<ExcelTransaction> = {},
): ExcelTransaction {
  return {
    index,
    date: "2024-01-11",
    amount: "-30.00",
    payee: "Grocer Mart",
    memo: "",
    category: "Food",
    account: "",
    checknum: "",
    cleared: "N",
    splits: [{ category: "Food", memo: "groceries", amount: "-30.00" }],
    split_count: 1,
    paired_index: null,
    txn_id: `G-${String(index)}`,
    rationale: "weekly groceries",
    ...overrides,
  };
}

/** The scripted `session.load_qif` result with distinct statistics values. */
export const qifLoaded: ScriptedFinish = {
  outcome: "succeeded",
  result: {
    path: "data/bank.qif",
    transaction_count: 12,
    stats: {
      transactions_parsed: 13,
      lines_read: 240,
      transactions_skipped: 14,
      errors: ["bad date on line 9"],
    },
  },
};

/** The scripted `session.load_excel` result. */
export const excelLoaded: ScriptedFinish = {
  outcome: "succeeded",
  result: {
    path: "data/budget.xlsx",
    row_count: 27,
    group_count: 15,
    transaction_count: 15,
  },
};

/**
 * A list result: unmatched bank rows 0 and 4, unmatched Excel rows 0 and 5, and the pair
 * (3, 2), whose rows repeat the display values of bank 0 and Excel 0.
 */
export const sampleList = {
  bank: [
    bankRow(4, { date: "2024-01-20", amount: "-8.00", payee: "Cafe" }),
    bankRow(0, { nonmatch_reason: "No Excel row with amount -30.00" }),
    bankRow(3),
  ],
  excel: [
    excelRow(5, { date: "2024-01-25", txn_id: "G-0009", split_count: 1 }),
    excelRow(0, { txn_id: "G-0001", split_count: 2 }),
    excelRow(2, { txn_id: "G-0001", split_count: 2 }),
  ],
  pairs: [{ bank_index: 3, excel_index: 2 }],
};

/** The callbacks passed to a rendered TransactionMatchView. */
export interface ViewCallbacks {
  readonly onPairCountChange: jest.Mock;
  readonly onExcelPathChange: jest.Mock;
}

/** Render TransactionMatchView for `api` with recording callbacks. */
export function renderView(api: FakeMergeApi): ViewCallbacks {
  const callbacks = {
    onPairCountChange: jest.fn(),
    onExcelPathChange: jest.fn(),
  };
  renderWithApi(api, createElement(TransactionMatchView, callbacks));
  return callbacks;
}

/** Render the view, load both files, and run Auto-match with the sample list. */
export async function matchedView(): Promise<FakeMergeApi> {
  const api = createFakeMergeApi();
  renderView(api);
  await loadSession(api);
  await autoMatch(api);
  return api;
}

/** Choose the input QIF and the Excel workbook through the Browse dialogs. */
export async function chooseFiles(api: FakeMergeApi): Promise<void> {
  api.queueOpen(["data/bank.qif"]);
  await clickButton("Browse for the input QIF");
  api.queueOpen(["data/budget.xlsx"]);
  await clickButton("Browse for the Excel workbook");
}

/** Choose both files and run a successful Load. */
export async function loadSession(api: FakeMergeApi): Promise<void> {
  await chooseFiles(api);
  api.task("session.load_qif", { finish: qifLoaded });
  api.task("session.load_excel", { finish: excelLoaded });
  await clickButton("Load");
}

/** Run a successful Auto-match whose list refresh returns `list`. */
export async function autoMatch(
  api: FakeMergeApi,
  list: unknown = sampleList,
): Promise<void> {
  api.task("match.transactions.run", {
    finish: {
      outcome: "succeeded",
      result: {
        pair_count: 1,
        unmatched_bank_count: 2,
        unmatched_excel_count: 2,
      },
    },
  });
  api.respond("match.transactions.list", list);
  await clickButton("Auto-match");
}
