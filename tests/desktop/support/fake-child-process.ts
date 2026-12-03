import { EventEmitter } from "node:events";
import { PassThrough } from "node:stream";

import type { ChildProcessLike, Logger } from "../../../desktop/main/ports";

/**
 * In-memory child process for lifecycle tests: PassThrough standard streams, an
 * EventEmitter for `exit` and `error`, and a recorder of `kill` calls. No process starts.
 */
export class FakeChildProcess extends EventEmitter implements ChildProcessLike {
  readonly stdin = new PassThrough();
  readonly stdout = new PassThrough();
  readonly stderr = new PassThrough();
  /** Every chunk written to standard input, in order. */
  readonly written: string[] = [];
  /** The number of `kill` calls. */
  killCount = 0;

  constructor() {
    super();
    this.stdin.setEncoding("utf8");
    this.stdin.on("data", (chunk: string) => {
      this.written.push(chunk);
    });
  }

  /** The parsed JSON messages written to standard input. */
  get messages(): Record<string, unknown>[] {
    return this.written
      .join("")
      .split("\n")
      .filter((line) => line !== "")
      .map((line) => {
        const parsed: unknown = JSON.parse(line);
        return typeof parsed === "object" && parsed !== null
          ? { ...parsed }
          : {};
      });
  }

  /** The methods of the requests written to standard input. */
  get methods(): unknown[] {
    return this.messages.map((message) => message.method);
  }

  /** Whether standard input was ended. */
  get stdinEnded(): boolean {
    return this.stdin.writableEnded;
  }

  kill(): boolean {
    this.killCount += 1;
    return true;
  }

  /** Write one JSON message as an NDJSON line on standard output. */
  sendMessage(message: unknown): void {
    this.stdout.write(`${JSON.stringify(message)}\n`);
  }

  /** Answer the request with `method` that was written last, with a result. */
  respond(method: string, result: unknown): void {
    this.sendMessage({ jsonrpc: "2.0", id: this.lastId(method), result });
  }

  /** Answer the request with `method` that was written last, with an error. */
  respondError(method: string, code: number, message: string): void {
    this.sendMessage({
      jsonrpc: "2.0",
      id: this.lastId(method),
      error: { code, message },
    });
  }

  /** Emit `exit` with the given code. */
  exit(code: number | null = 0): void {
    this.emit("exit", code, null);
  }

  /** Return the id of the last written request with `method`. */
  lastId(method: string): unknown {
    const matching = this.messages.filter(
      (message) => message.method === method,
    );
    const last = matching[matching.length - 1];
    if (last === undefined) {
      throw new Error(`No ${method} request was written.`);
    }
    return last.id;
  }
}

/** A logger whose four methods are Jest mocks. */
export interface FakeLogger extends Logger {
  readonly debug: jest.Mock;
  readonly info: jest.Mock;
  readonly warn: jest.Mock;
  readonly error: jest.Mock;
}

/** Create a logger whose methods record their calls. */
export function createFakeLogger(): FakeLogger {
  return {
    debug: jest.fn(),
    info: jest.fn(),
    warn: jest.fn(),
    error: jest.fn(),
  };
}
