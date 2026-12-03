import type { Clock, LogDetails, Logger } from "./ports";

/** The console methods the logger writes to. */
export interface LogSink {
  debug(line: string): void;
  info(line: string): void;
  warn(line: string): void;
  error(line: string): void;
}

/**
 * Format one log line: UTC timestamp, level, message, and JSON details when present.
 *
 * @param clock The clock that stamps the line.
 * @param level The level name.
 * @param message The message.
 * @param details Optional structured details.
 * @returns The line.
 */
function formatLine(
  clock: Clock,
  level: string,
  message: string,
  details: LogDetails | undefined,
): string {
  const suffix = details === undefined ? "" : ` ${JSON.stringify(details)}`;
  return `${clock.now().toISOString()} ${level} ${message}${suffix}`;
}

/**
 * Create a Logger that writes timestamped lines to `sink` (the console by default).
 *
 * @param options The clock and an optional sink.
 * @returns The logger.
 */
export function createConsoleLogger(options: {
  readonly clock: Clock;
  readonly sink?: LogSink;
}): Logger {
  const sink = options.sink ?? console;
  const clock = options.clock;
  return {
    debug: (message, details) => {
      sink.debug(formatLine(clock, "DEBUG", message, details));
    },
    info: (message, details) => {
      sink.info(formatLine(clock, "INFO", message, details));
    },
    warn: (message, details) => {
      sink.warn(formatLine(clock, "WARN", message, details));
    },
    error: (message, details) => {
      sink.error(formatLine(clock, "ERROR", message, details));
    },
  };
}
