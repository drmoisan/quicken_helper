import type { TimerHandle, Timers } from "../../../desktop/main/ports";

interface ScheduledTask {
  readonly due: number;
  readonly sequence: number;
  readonly callback: () => void;
  cancelled: boolean;
}

/**
 * Manual Timers implementation for unit tests. Time moves only through `advanceBy`, which
 * runs due callbacks in due-time order, including callbacks scheduled while it runs.
 */
export class FakeScheduler implements Timers {
  private current = 0;
  private sequence = 0;
  private tasks: ScheduledTask[] = [];

  /** The simulated time in milliseconds since the scheduler was created. */
  get now(): number {
    return this.current;
  }

  /** The delays (relative to now) of the callbacks still waiting to run. */
  get pendingDelays(): number[] {
    return this.tasks
      .filter((task) => !task.cancelled)
      .map((task) => task.due - this.current);
  }

  schedule(callback: () => void, delayMs: number): TimerHandle {
    const task: ScheduledTask = {
      due: this.current + delayMs,
      sequence: this.sequence,
      callback,
      cancelled: false,
    };
    this.sequence += 1;
    this.tasks.push(task);
    return {
      cancel: () => {
        task.cancelled = true;
      },
    };
  }

  /**
   * Advance simulated time and run every callback that falls due.
   *
   * @param ms The number of milliseconds to advance.
   */
  advanceBy(ms: number): void {
    const target = this.current + ms;
    for (;;) {
      const next = this.nextDue(target);
      if (next === undefined) {
        break;
      }
      this.tasks = this.tasks.filter((task) => task !== next);
      this.current = next.due;
      next.callback();
    }
    this.current = target;
  }

  /** Return the earliest live task due at or before `target`. */
  private nextDue(target: number): ScheduledTask | undefined {
    this.tasks = this.tasks.filter((task) => !task.cancelled);
    let earliest: ScheduledTask | undefined;
    for (const task of this.tasks) {
      const earlier =
        earliest === undefined ||
        task.due < earliest.due ||
        (task.due === earliest.due && task.sequence < earliest.sequence);
      if (task.due <= target && earlier) {
        earliest = task;
      }
    }
    return earliest;
  }
}

/** The settled value of a tracked promise, or undefined while it is pending. */
export interface TrackedPromise<T> {
  readonly value: T | undefined;
  readonly settled: boolean;
}

/**
 * Record the value of `promise` once it resolves, so a test can assert that it has or
 * has not settled after flushPromises.
 */
export function trackPromise<T>(promise: Promise<T>): TrackedPromise<T> {
  const state: { value: T | undefined; settled: boolean } = {
    value: undefined,
    settled: false,
  };
  void promise.then((value) => {
    state.value = value;
    state.settled = true;
    return value;
  });
  return state;
}

/** Let pending promise callbacks run; uses no timer. */
export async function flushPromises(): Promise<void> {
  for (let index = 0; index < 20; index += 1) {
    await Promise.resolve();
  }
}
