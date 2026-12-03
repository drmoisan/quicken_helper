import {
  DEFAULT_MAX_LINE_LENGTH,
  NdjsonFramer,
} from "../../../desktop/main/ndjson-framer";
import {
  createFakeLogger,
  type FakeLogger,
} from "../support/fake-child-process";

describe("NdjsonFramer", () => {
  let lines: string[];
  let logger: FakeLogger;

  beforeEach(() => {
    lines = [];
    logger = createFakeLogger();
  });

  afterEach(() => {
    jest.resetAllMocks();
  });

  /** Create a framer that collects lines into `lines`. */
  function createFramer(maxLineLength?: number): NdjsonFramer {
    return new NdjsonFramer({
      onLine: (line) => lines.push(line),
      logger,
      ...(maxLineLength === undefined ? {} : { maxLineLength }),
    });
  }

  it("joins a message split across chunks", () => {
    // Arrange
    const framer = createFramer();

    // Act
    framer.push('{"a":');
    framer.push("1}");
    framer.push("\n");

    // Assert
    expect(lines).toEqual(['{"a":1}']);
  });

  it("splits several messages in one chunk", () => {
    // Arrange
    const framer = createFramer();

    // Act
    framer.push('{"a":1}\n{"b":2}\n{"c":');

    // Assert
    expect(lines).toEqual(['{"a":1}', '{"b":2}']);
  });

  it("strips CRLF", () => {
    // Arrange
    const framer = createFramer();

    // Act
    framer.push('{"a":1}\r\n{"b":2}\r');
    framer.push("\n");

    // Assert
    expect(lines).toEqual(['{"a":1}', '{"b":2}']);
  });

  it("skips empty lines", () => {
    // Arrange
    const framer = createFramer();

    // Act
    framer.push('\n\r\n  \n{"a":1}\n\n');

    // Assert
    expect(lines).toEqual(['{"a":1}']);
  });

  it("default maximum is 16 MiB", () => {
    // Arrange
    const framer = createFramer();
    const atMaximum = "x".repeat(16777216);

    // Act
    framer.push(`${atMaximum}\n`);
    framer.push(`${atMaximum}y\n`);

    // Assert
    expect(DEFAULT_MAX_LINE_LENGTH).toBe(16777216);
    expect(lines).toHaveLength(1);
    expect(logger.warn).toHaveBeenCalledTimes(1);
  });

  it("accepts a line at the maximum and discards a longer line with a log entry", () => {
    // Arrange
    const framer = createFramer(5);

    // Act
    framer.push("12345\n");
    framer.push("123456\n");
    framer.push("12345\r\n");
    framer.push("1234567");
    framer.push("89\nok\n");

    // Assert
    expect(lines).toEqual(["12345", "12345", "ok"]);
    expect(logger.warn).toHaveBeenCalledTimes(2);
    expect(logger.warn).toHaveBeenCalledWith(
      "Discarded an NDJSON line longer than the maximum.",
      expect.objectContaining({ maxLineLength: 5 }),
    );
  });

  it("encode writes compact JSON with a trailing newline", () => {
    // Arrange
    const framer = createFramer();

    // Act
    const encoded = framer.encode({ jsonrpc: "2.0", id: 1 });

    // Assert
    expect(encoded).toBe('{"jsonrpc":"2.0","id":1}\n');
  });
});
