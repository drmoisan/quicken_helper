import { systemTimers } from "../../../desktop/main/system-timers";

describe("systemTimers", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("runs the callback after the delay", () => {
    // Arrange
    const callback = jest.fn();
    systemTimers.schedule(callback, 500);

    // Act
    jest.advanceTimersByTime(499);
    const before = callback.mock.calls.length;
    jest.advanceTimersByTime(1);

    // Assert
    expect(before).toBe(0);
    expect(callback).toHaveBeenCalledTimes(1);
  });

  it("does not run a cancelled callback", () => {
    // Arrange
    const callback = jest.fn();
    const handle = systemTimers.schedule(callback, 500);

    // Act
    handle.cancel();
    jest.advanceTimersByTime(1000);

    // Assert
    expect(callback).not.toHaveBeenCalled();
  });
});
