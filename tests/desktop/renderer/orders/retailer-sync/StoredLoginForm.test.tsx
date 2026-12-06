/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";

import { FakeQuickenHelperApi } from "../../../support/fake-quicken-helper-api";
import { flushPromises } from "../../../support/fake-scheduler";
import { StoredLoginForm } from "../../../../../desktop/renderer/orders/retailer-sync/StoredLoginForm";

/** A synthetic password used only by these tests. */
const SYNTHETIC_PASSWORD = "synthetic-pass-0001";

/** Render the form of `walmart` with `storePassword` and return the change callback. */
function renderForm(
  api: FakeQuickenHelperApi,
  storePassword: boolean,
): { onChanged: jest.Mock; rerender: (storePassword: boolean) => void } {
  const onChanged = jest.fn();
  const view = render(
    <StoredLoginForm
      api={api}
      retailer="walmart"
      label="Example Retailer"
      storePassword={storePassword}
      onChanged={onChanged}
    />,
  );
  return {
    onChanged,
    rerender: (next) => {
      view.rerender(
        <StoredLoginForm
          api={api}
          retailer="walmart"
          label="Example Retailer"
          storePassword={next}
          onChanged={onChanged}
        />,
      );
    },
  };
}

/** The password input. */
function passwordInput(): HTMLInputElement {
  const input = screen.getByLabelText("Example Retailer password");
  if (!(input instanceof HTMLInputElement)) {
    throw new Error("The password field is not an input.");
  }
  return input;
}

/** Type a synthetic user name and password into the form. */
function typeLogin(): void {
  fireEvent.change(screen.getByLabelText("Example Retailer user name"), {
    target: { value: "synthetic-user" },
  });
  fireEvent.change(passwordInput(), { target: { value: SYNTHETIC_PASSWORD } });
}

describe("StoredLoginForm", () => {
  afterEach(() => {
    cleanup();
    jest.resetAllMocks();
  });

  it("option is off with nothing stored", () => {
    // Arrange
    const api = new FakeQuickenHelperApi();

    // Act
    renderForm(api, false);

    // Assert
    expect(screen.getByText("Stored login: off")).toBeVisible();
    expect(screen.getByRole("button", { name: "Store login" })).toBeDisabled();
    expect(api.invoke).not.toHaveBeenCalled();
  });

  it("storing sends set_login for its retailer and clears the password input", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    api.invoke.mockResolvedValueOnce({ ok: true, result: { stored: true } });
    const { onChanged, rerender } = renderForm(api, false);
    typeLogin();

    // Act
    fireEvent.click(screen.getByRole("button", { name: "Store login" }));
    await act(flushPromises);
    rerender(true);

    // Assert
    expect(api.invoke.mock.calls).toEqual([
      [
        "orders.sync.set_login",
        {
          retailer: "walmart",
          username: "synthetic-user",
          password: SYNTHETIC_PASSWORD,
        },
      ],
    ]);
    expect(passwordInput()).toHaveValue("");
    expect(onChanged).toHaveBeenCalledTimes(1);
    expect(screen.getByText("Stored login: on")).toBeVisible();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("clearing sends clear_login and shows the option off", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    api.invoke.mockResolvedValueOnce({ ok: true, result: { cleared: true } });
    const { onChanged, rerender } = renderForm(api, true);

    // Act
    fireEvent.click(screen.getByRole("button", { name: "Clear login" }));
    await act(flushPromises);
    rerender(false);

    // Assert
    expect(api.invoke.mock.calls).toEqual([
      ["orders.sync.clear_login", { retailer: "walmart" }],
    ]);
    expect(onChanged).toHaveBeenCalledTimes(1);
    expect(screen.getByText("Stored login: off")).toBeVisible();
  });

  it("no rendered text holds the stored password", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    api.invoke.mockResolvedValueOnce({ ok: true, result: { stored: true } });
    const { container } = render(
      <StoredLoginForm
        api={api}
        retailer="target"
        label="Example Retailer"
        storePassword={true}
        onChanged={jest.fn()}
      />,
    );
    typeLogin();

    // Act
    fireEvent.click(screen.getByRole("button", { name: "Store login" }));
    await act(flushPromises);

    // Assert
    expect(container.textContent).not.toContain(SYNTHETIC_PASSWORD);
    expect(container.innerHTML).not.toContain(SYNTHETIC_PASSWORD);
    expect(passwordInput()).toHaveValue("");
  });

  it("shows an alert and empties the password when the call fails or rejects", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    api.invoke.mockResolvedValueOnce({
      ok: false,
      error: { code: -32603, message: "internal error" },
    });
    api.invoke.mockRejectedValueOnce(new Error("bridge closed"));
    renderForm(api, false);

    // Act
    typeLogin();
    fireEvent.click(screen.getByRole("button", { name: "Store login" }));
    await act(flushPromises);
    const afterFailure = passwordInput().value;
    fireEvent.click(screen.getByRole("button", { name: "Clear login" }));
    await act(flushPromises);

    // Assert
    expect(afterFailure).toBe("");
    expect(screen.getByRole("alert")).toHaveTextContent(
      "The stored login could not be changed.",
    );
    expect(api.invoke).toHaveBeenCalledTimes(2);
  });
});
