/**
 * Source of the current time. Code reads time only through an injected Clock, so tests
 * supply a fixed time and never depend on the system clock.
 */
export interface Clock {
  /** Return the current time. */
  now(): Date;
}

/**
 * Return the number of milliseconds from `start` to the clock's current time.
 *
 * @param clock The clock to read; it is read exactly once.
 * @param start The start time.
 * @returns The elapsed milliseconds, zero or greater.
 * @throws {RangeError} When `start` is later than the clock's current time.
 */
export function elapsedMilliseconds(clock: Clock, start: Date): number {
  const now = clock.now();
  const elapsed = now.getTime() - start.getTime();
  if (elapsed < 0) {
    throw new RangeError(
      `Start time ${start.toISOString()} is later than the current time ${now.toISOString()}.`,
    );
  }
  return elapsed;
}
