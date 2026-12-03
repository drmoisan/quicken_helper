/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import {
  act,
  cleanup,
  render,
  renderHook,
  screen,
} from "@testing-library/react";
import type { JSX } from "react";

import { FakeQuickenHelperApi } from "../../support/fake-quicken-helper-api";
import {
  MergeApiProvider,
  callMethod,
  createMergeApi,
  useMergeApi,
  useMergeStatus,
} from "../../../../desktop/renderer/merge/mergeApi";
import { createFakeMergeApi } from "./fakeMergeApi";

function StatusProbe(): JSX.Element {
  return <p>{useMergeStatus()}</p>;
}

describe("mergeApi", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("useMergeApi returns the provided api", () => {
    // Arrange
    const api = createFakeMergeApi();

    // Act
    const { result } = renderHook(() => useMergeApi(), {
      wrapper: ({ children }) => (
        <MergeApiProvider api={api}>{children}</MergeApiProvider>
      ),
    });

    // Assert
    expect(result.current).toBe(api);
  });

  it("useMergeApi throws outside a provider", () => {
    // Arrange
    const consoleError = jest
      .spyOn(console, "error")
      .mockImplementation(() => undefined);

    // Act
    const renderOutside = (): unknown => renderHook(() => useMergeApi());

    // Assert
    expect(renderOutside).toThrow(
      "useMergeApi must be called inside a MergeApiProvider.",
    );
    consoleError.mockRestore();
  });

  it("status change re-renders consumers", () => {
    // Arrange
    const api = createFakeMergeApi({ status: null });
    render(
      <MergeApiProvider api={api}>
        <StatusProbe />
      </MergeApiProvider>,
    );
    const before = screen.getByText("connecting");

    // Act
    act(() => {
      api.setStatus({
        state: "restarting",
        attempt: 1,
        reason: "process_exit",
      });
    });

    // Assert
    expect(before).toHaveTextContent("restarting");
  });

  it("createMergeApi forwards every member to the bridge", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    const status = createFakeMergeApi().status;
    const api = createMergeApi(bridge, status);
    const listener = jest.fn();

    // Act
    const outcome = await api.invoke("match.transactions.list", {});
    const unsubscribe = api.onNotification(listener);
    const listenersWhileSubscribed = bridge.notificationListeners.size;
    unsubscribe?.();
    await api.openFile({ title: "Open" });
    await api.saveFile({ title: "Save" });

    // Assert
    expect(outcome).toEqual({ ok: true, result: { task_id: "t" } });
    expect(bridge.invoke).toHaveBeenCalledWith("match.transactions.list", {});
    expect(listenersWhileSubscribed).toBe(1);
    expect(bridge.notificationListeners.size).toBe(0);
    expect(bridge.openFile).toHaveBeenCalledWith({ title: "Open" });
    expect(bridge.saveFile).toHaveBeenCalledWith({ title: "Save" });
    expect(api.status).toBe(status);
  });

  it("callMethod maps a rejected call to internal error", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.reject("match.transactions.list", new Error("bridge lost"));

    // Act
    const outcome = await callMethod(api, "match.transactions.list", {});

    // Assert
    expect(outcome).toEqual({
      ok: false,
      error: { code: -32603, message: "bridge lost" },
    });
  });

  it("callMethod maps a non-Error rejection to internal error", async () => {
    // Arrange
    const api = {
      ...createFakeMergeApi(),
      invoke: jest.fn().mockRejectedValue("plain failure"),
    };

    // Act
    const outcome = await callMethod(api, "match.transactions.list", {});

    // Assert
    expect(outcome).toEqual({
      ok: false,
      error: { code: -32603, message: "plain failure" },
    });
  });
});
