import type { Timers } from "./ports";

/** Timers over the global timer functions; one of two files on the determinism allowlist. */
export const systemTimers: Timers = {
  schedule: (callback, delayMs) => {
    const handle = setTimeout(callback, delayMs);
    return {
      cancel: () => {
        clearTimeout(handle);
      },
    };
  },
};
