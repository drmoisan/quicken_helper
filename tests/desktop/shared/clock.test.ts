import { elapsedMilliseconds, type Clock } from "../../../desktop/shared/clock";

/** A fake clock whose now() returns a fixed time, with its mock exposed for call checks. */
function createFakeClock(isoTime: string): {
  clock: Clock;
  now: jest.Mock<Date, []>;
} {
  const now = jest.fn<Date, []>(() => new Date(isoTime));
  return { clock: { now }, now };
}

describe("elapsedMilliseconds", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("returns elapsed milliseconds", () => {
    // Arrange
    const { clock } = createFakeClock("2026-01-01T00:00:01.500Z");
    const start = new Date("2026-01-01T00:00:00.000Z");

    // Act
    const elapsed = elapsedMilliseconds(clock, start);

    // Assert
    expect(elapsed).toBe(1500);
  });

  it("returns zero when start equals now", () => {
    // Arrange
    const { clock } = createFakeClock("2026-01-01T12:00:00.000Z");
    const start = new Date("2026-01-01T12:00:00.000Z");

    // Act
    const elapsed = elapsedMilliseconds(clock, start);

    // Assert
    expect(elapsed).toBe(0);
  });

  it("throws RangeError when start is later than now", () => {
    // Arrange
    const { clock } = createFakeClock("2026-01-01T00:00:00.000Z");
    const start = new Date("2026-01-01T00:00:00.001Z");

    // Act
    const act = (): number => elapsedMilliseconds(clock, start);

    // Assert
    expect(act).toThrow(RangeError);
  });

  it("reads the injected clock once", () => {
    // Arrange
    const { clock, now } = createFakeClock("2026-01-01T00:00:05.000Z");
    const start = new Date("2026-01-01T00:00:00.000Z");

    // Act
    elapsedMilliseconds(clock, start);

    // Assert
    expect(now).toHaveBeenCalledTimes(1);
  });
});
