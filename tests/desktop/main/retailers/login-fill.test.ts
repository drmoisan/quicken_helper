import type { RequestSender } from "../../../../desktop/main/json-rpc-client";
import {
  LOCATOR_SCRIPT,
  PASSWORD_FOCUS_SCRIPT,
  runLoginFill,
  type LoginFillDeps,
} from "../../../../desktop/main/retailers/login-fill";
import type { InvokeOutcome } from "../../../../desktop/shared/ipc/bridge-api";
import type { SyncState } from "../../../../desktop/shared/retailer-sync/sync-state";
import {
  createFakeLogger,
  type FakeLogger,
} from "../../support/fake-child-process";
import { FakeRetailerWindow } from "../../support/fake-retailer-window";
import {
  SYNTHETIC_HOST,
  syntheticProfile,
} from "../../support/synthetic-retailer-profile";

const LOGIN_STATE: SyncState = {
  state: "login_required",
  origin: "user",
  windowVisible: true,
  fillOffered: true,
  fillAttempted: true,
};

const SECRET = {
  enabled: true,
  username: "synthetic-user",
  password: "synthetic-password",
};

interface Fixture {
  readonly deps: LoginFillDeps;
  readonly window: FakeRetailerWindow;
  readonly logger: FakeLogger;
  readonly request: jest.Mock;
  state: SyncState;
}

/** Build a fill fixture whose every precondition holds unless changed. */
function fixture(
  reply: InvokeOutcome<unknown> = { ok: true, result: SECRET },
): Fixture {
  const window = new FakeRetailerWindow();
  window.visible = true;
  window.webContents.currentUrl = `https://${SYNTHETIC_HOST}/login?next=orders`;
  window.webContents.scriptResult = {
    passwordInputs: 1,
    usernameFocused: true,
    focused: true,
  };
  const logger = createFakeLogger();
  const request = jest.fn(() => Promise.resolve(reply));
  const sender: RequestSender = { request };
  const result: Fixture = {
    window,
    logger,
    request,
    state: LOGIN_STATE,
    deps: {
      retailer: "target",
      profile: syntheticProfile(),
      window,
      sender,
      getState: () => result.state,
      logger,
    },
  };
  return result;
}

describe("runLoginFill", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("fills once when every precondition holds", async () => {
    // Arrange
    const { deps, window, request } = fixture();

    // Act
    const outcome = await runLoginFill(deps);

    // Assert
    expect(outcome).toBe("filled");
    expect(request).toHaveBeenCalledTimes(1);
    expect(request).toHaveBeenCalledWith(
      "orders.sync.login_secret",
      { retailer: "target" },
      { timeoutMs: 10_000 },
    );
    expect(window.webContents.insertedTexts).toEqual([
      "synthetic-user",
      "synthetic-password",
    ]);
  });

  it.each<[string, (fx: Fixture) => void]>([
    [
      "opt-in off",
      (fx) => {
        fx.request.mockResolvedValue({ ok: true, result: { enabled: false } });
      },
    ],
    [
      "state not login_required",
      (fx) => {
        fx.state = {
          state: "challenge_shown",
          origin: "user",
          windowVisible: true,
        };
      },
    ],
    [
      "window hidden",
      (fx) => {
        fx.window.visible = false;
      },
    ],
    [
      "non-https",
      (fx) => {
        fx.window.webContents.currentUrl = `http://${SYNTHETIC_HOST}/login`;
      },
    ],
    [
      "foreign host",
      (fx) => {
        fx.window.webContents.currentUrl = "https://other.invalid/login";
      },
    ],
    [
      "non-login path",
      (fx) => {
        fx.window.webContents.currentUrl = `https://${SYNTHETIC_HOST}/orders`;
      },
    ],
    [
      "zero inputs",
      (fx) => {
        fx.window.webContents.scriptResult = {
          passwordInputs: 0,
          focused: false,
        };
      },
    ],
    [
      "several inputs",
      (fx) => {
        fx.window.webContents.scriptResult = {
          passwordInputs: 2,
          focused: false,
        };
      },
    ],
    [
      "result not an object",
      (fx) => {
        fx.request.mockResolvedValue({ ok: true, result: "synthetic-text" });
      },
    ],
    [
      "sidecar error",
      (fx) => {
        fx.request.mockResolvedValue({
          ok: false,
          error: { code: -32002, message: "invalid_state" },
        });
      },
    ],
    [
      "password focus failed",
      (fx) => {
        fx.window.webContents.scriptResult = {
          passwordInputs: 1,
          usernameFocused: false,
          focused: false,
        };
      },
    ],
  ])(
    "inserts nothing when a precondition is false (%s)",
    async (_name, change) => {
      // Arrange
      const fx = fixture();
      change(fx);

      // Act
      const outcome = await runLoginFill(fx.deps);

      // Assert
      expect(outcome).not.toBe("filled");
      expect(fx.window.webContents.insertedTexts).toEqual([]);
    },
  );

  it("passes the secret only to insertText and the locator text is identical for two secrets", async () => {
    // Arrange
    const first = fixture();
    const second = fixture({
      ok: true,
      result: {
        enabled: true,
        username: "synthetic-user-two",
        password: "synthetic-password-two",
      },
    });

    // Act
    await runLoginFill(first.deps);
    await runLoginFill(second.deps);

    // Assert
    expect(first.window.webContents.scripts).toEqual([
      LOCATOR_SCRIPT,
      PASSWORD_FOCUS_SCRIPT,
    ]);
    expect(second.window.webContents.scripts).toEqual(
      first.window.webContents.scripts,
    );
    const scriptText = first.window.webContents.scripts.join("\n");
    expect(scriptText).not.toContain("synthetic");
    expect(second.window.webContents.insertedTexts).toEqual([
      "synthetic-user-two",
      "synthetic-password-two",
    ]);
  });

  it("sends no click, key, or submit input", async () => {
    // Arrange
    const { deps, window } = fixture();

    // Act
    await runLoginFill(deps);

    // Assert: no input event, and neither script submits or clicks.
    expect(window.webContents.inputEvents).toEqual([]);
    for (const script of [LOCATOR_SCRIPT, PASSWORD_FOCUS_SCRIPT]) {
      expect(script).not.toMatch(/submit|click|dispatchEvent|KeyboardEvent/);
    }
  });

  it("discards a secret that arrives after the state left login_required", async () => {
    // Arrange: the state changes while the secret request is in flight.
    const fx = fixture();
    fx.request.mockImplementation(() => {
      fx.state = {
        state: "challenge_shown",
        origin: "user",
        windowVisible: true,
      };
      return Promise.resolve({ ok: true, result: SECRET });
    });

    // Act
    const outcome = await runLoginFill(fx.deps);

    // Assert
    expect(outcome).toBe("precondition_failed");
    expect(fx.window.webContents.insertedTexts).toEqual([]);
    expect(fx.window.webContents.scripts).toEqual([]);
  });

  it("re-checks before each insert and skips the user name when no field was focused", async () => {
    // Arrange
    const leaves = fixture();
    const originalInsert = leaves.window.webContents.insertText.bind(
      leaves.window.webContents,
    );
    jest
      .spyOn(leaves.window.webContents, "insertText")
      .mockImplementation(async (text) => {
        await originalInsert(text);
        leaves.window.visible = false;
      });
    const noName = fixture();
    noName.window.webContents.scriptResult = {
      passwordInputs: 1,
      usernameFocused: false,
      focused: true,
    };
    const hiddenBeforeName = fixture();
    jest
      .spyOn(
        hiddenBeforeName.window.webContents,
        "executeJavaScriptInIsolatedWorld",
      )
      .mockImplementation(() => {
        hiddenBeforeName.window.visible = false;
        return Promise.resolve({ passwordInputs: 1, usernameFocused: true });
      });

    // Act
    const leavesOutcome = await runLoginFill(leaves.deps);
    const noNameOutcome = await runLoginFill(noName.deps);
    const hiddenOutcome = await runLoginFill(hiddenBeforeName.deps);

    // Assert
    expect(leavesOutcome).toBe("precondition_failed");
    expect(leaves.window.webContents.insertedTexts).toEqual(["synthetic-user"]);
    expect(noNameOutcome).toBe("filled");
    expect(noName.window.webContents.insertedTexts).toEqual([
      "synthetic-password",
    ]);
    expect(hiddenOutcome).toBe("precondition_failed");
    expect(hiddenBeforeName.window.webContents.insertedTexts).toEqual([]);
  });

  it("logs no user name or password", async () => {
    // Arrange
    const { deps, logger } = fixture();

    // Act
    await runLoginFill(deps);

    // Assert
    const logged = JSON.stringify([
      logger.debug.mock.calls,
      logger.info.mock.calls,
      logger.warn.mock.calls,
      logger.error.mock.calls,
    ]);
    expect(logger.info).toHaveBeenCalledWith("Retailer login fill finished.", {
      retailer: "target",
      outcome: "filled",
    });
    expect(logged).not.toContain("synthetic-user");
    expect(logged).not.toContain("synthetic-password");
  });
});
