import type { Clock } from "./ports";

/** Clock over the system time; one of two files on the determinism allowlist. */
export const systemClock: Clock = { now: () => new Date(Date.now()) };
