import {
  createConsoleLogger,
  type LogSink,
} from "../../../desktop/main/console-logger";

const stamp = "2026-01-02T03:04:05.000Z";

/** A sink whose four methods are Jest mocks, and a logger over a fixed clock. */
function setup(): {
  sink: Record<keyof LogSink, jest.Mock<undefined, [string]>>;
  logger: ReturnType<typeof createConsoleLogger>;
} {
  const sink = {
    debug: jest.fn<undefined, [string]>(),
    info: jest.fn<undefined, [string]>(),
    warn: jest.fn<undefined, [string]>(),
    error: jest.fn<undefined, [string]>(),
  };
  const logger = createConsoleLogger({
    clock: { now: () => new Date(stamp) },
    sink,
  });
  return { sink, logger };
}

describe("createConsoleLogger", () => {
  afterEach(() => {
    jest.restoreAllMocks();
    jest.resetAllMocks();
  });

  it("writes a debug line", () => {
    // Arrange
    const { sink, logger } = setup();

    // Act
    logger.debug("Probe.");

    // Assert
    expect(sink.debug).toHaveBeenCalledWith(`${stamp} DEBUG Probe.`);
  });

  it("writes an info line with details", () => {
    // Arrange
    const { sink, logger } = setup();

    // Act
    logger.info("Sidecar state changed.", { from: "stopped", to: "starting" });

    // Assert
    expect(sink.info).toHaveBeenCalledWith(
      `${stamp} INFO Sidecar state changed. {"from":"stopped","to":"starting"}`,
    );
  });

  it("writes a warn line", () => {
    // Arrange
    const { sink, logger } = setup();

    // Act
    logger.warn("Restarting the sidecar.", { attempt: 1 });

    // Assert
    expect(sink.warn).toHaveBeenCalledWith(
      `${stamp} WARN Restarting the sidecar. {"attempt":1}`,
    );
  });

  it("writes an error line", () => {
    // Arrange
    const { sink, logger } = setup();

    // Act
    logger.error("The sidecar entered a fatal state.");

    // Assert
    expect(sink.error).toHaveBeenCalledWith(
      `${stamp} ERROR The sidecar entered a fatal state.`,
    );
  });

  it("writes to the console without a sink", () => {
    // Arrange
    const info = jest
      .spyOn(console, "info")
      .mockImplementation(() => undefined);
    const logger = createConsoleLogger({
      clock: { now: () => new Date(stamp) },
    });

    // Act
    logger.info("Started.");

    // Assert
    expect(info).toHaveBeenCalledWith(`${stamp} INFO Started.`);
  });
});
