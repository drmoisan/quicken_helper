import type { Logger } from "./ports";

/** Default maximum length of one buffered line: 16 MiB of characters. */
export const DEFAULT_MAX_LINE_LENGTH = 16 * 1024 * 1024;

/** Options of an NdjsonFramer. */
export interface NdjsonFramerOptions {
  /** Receives each complete, non-empty line without its line ending. */
  readonly onLine: (line: string) => void;
  /** Receives a warning for each discarded oversize line. */
  readonly logger: Logger;
  /** Maximum line length in characters; defaults to DEFAULT_MAX_LINE_LENGTH. */
  readonly maxLineLength?: number;
}

/**
 * Split a stream of text chunks into newline-delimited lines (NDJSON framing).
 *
 * It buffers partial lines across chunks, splits on `\n`, strips one trailing `\r`, skips
 * empty lines, and discards a line longer than the maximum with a warning. A discarded
 * line is skipped up to its terminating newline, so buffering stays bounded.
 */
export class NdjsonFramer {
  private readonly onLine: (line: string) => void;
  private readonly logger: Logger;
  private readonly maxLineLength: number;
  private buffer = "";
  private discarding = false;

  /**
   * @param options The line callback, logger, and optional maximum line length.
   */
  constructor(options: NdjsonFramerOptions) {
    this.onLine = options.onLine;
    this.logger = options.logger;
    this.maxLineLength = options.maxLineLength ?? DEFAULT_MAX_LINE_LENGTH;
  }

  /**
   * Add one chunk of text; every line it completes is passed to `onLine`.
   *
   * @param chunk The next chunk of the stream.
   */
  push(chunk: string): void {
    let rest = chunk;
    let newline = rest.indexOf("\n");
    // Each newline in the chunk completes the buffered line; the tail stays buffered.
    while (newline !== -1) {
      this.append(rest.slice(0, newline));
      this.completeLine();
      rest = rest.slice(newline + 1);
      newline = rest.indexOf("\n");
    }
    this.append(rest);
  }

  /**
   * Serialize one message as an NDJSON line.
   *
   * @param message The JSON-serializable message.
   * @returns The JSON text followed by `\n`.
   */
  encode(message: unknown): string {
    return `${JSON.stringify(message)}\n`;
  }

  /** Add text to the current line, switching to discard mode when it grows too long. */
  private append(text: string): void {
    if (this.discarding) {
      return;
    }
    this.buffer += text;
    // One extra character is allowed for a trailing "\r" that completeLine strips.
    if (this.buffer.length > this.maxLineLength + 1) {
      this.discardOversize(this.buffer.length);
      this.discarding = true;
    }
  }

  /** Emit the buffered line, or end discard mode when the line was discarded. */
  private completeLine(): void {
    const buffered = this.buffer;
    this.buffer = "";
    if (this.discarding) {
      this.discarding = false;
      return;
    }
    const line = buffered.endsWith("\r") ? buffered.slice(0, -1) : buffered;
    if (line.length > this.maxLineLength) {
      this.discardOversize(line.length);
      return;
    }
    if (line.trim() === "") {
      return;
    }
    this.onLine(line);
  }

  /** Log one discarded oversize line. */
  private discardOversize(length: number): void {
    this.buffer = "";
    this.logger.warn("Discarded an NDJSON line longer than the maximum.", {
      length,
      maxLineLength: this.maxLineLength,
    });
  }
}
