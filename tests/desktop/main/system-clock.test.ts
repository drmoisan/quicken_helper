import { systemClock } from "../../../desktop/main/system-clock";

describe("systemClock", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("returns the current system time", () => {
    // Arrange
    jest.setSystemTime(new Date("2026-01-02T03:04:05.000Z"));

    // Act
    const now = systemClock.now();

    // Assert
    expect(now.toISOString()).toBe("2026-01-02T03:04:05.000Z");
  });

  it("follows the system time as it advances", () => {
    // Arrange
    jest.setSystemTime(new Date("2026-01-02T03:04:05.000Z"));
    const first = systemClock.now();

    // Act
    jest.advanceTimersByTime(1500);
    const second = systemClock.now();

    // Assert
    expect(second.getTime() - first.getTime()).toBe(1500);
  });
});
