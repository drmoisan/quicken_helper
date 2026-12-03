import { readFileSync } from "node:fs";
import path from "node:path";

import {
  buildContentSecurityPolicy,
  buildWindowOptions,
  isAllowedNavigation,
  isTrustedSender,
} from "../../../desktop/main/window-options";
import { fakeEvent } from "../support/fake-ipc-main";

const indexUrl = "file:///app/dist/renderer/index.html";

describe("window-options", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("sets the four webPreferences security values", () => {
    // Arrange
    const preloadPath = "/app/dist/desktop/preload.cjs";

    // Act
    const options = buildWindowOptions(preloadPath);

    // Assert
    expect(options.webPreferences).toMatchObject({
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      webSecurity: true,
    });
  });

  it("sets the preload path", () => {
    // Arrange
    const preloadPath = "/app/dist/desktop/preload.cjs";

    // Act
    const options = buildWindowOptions(preloadPath);

    // Assert
    expect(options.webPreferences?.preload).toBe(preloadPath);
  });

  it("buildContentSecurityPolicy returns the spec CSP string", () => {
    // Arrange
    const expected =
      "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'";

    // Act
    const policy = buildContentSecurityPolicy();

    // Assert
    expect(policy).toBe(expected);
  });

  it("index.html CSP meta equals buildContentSecurityPolicy", () => {
    // Arrange
    // eslint-disable-next-line security/detect-non-literal-fs-filename -- the path is the committed renderer index.html resolved from this test file.
    const html = readFileSync(
      path.resolve(__dirname, "../../../desktop/renderer/index.html"),
      "utf8",
    );
    const meta =
      /<meta\s+http-equiv="Content-Security-Policy"\s+content="([^"]*)"/.exec(
        html,
      );

    // Act
    const content = meta?.[1];

    // Assert
    expect(content).toBe(buildContentSecurityPolicy());
  });

  it("isTrustedSender accepts the main webContents with the index.html URL", () => {
    // Arrange
    const webContents = { id: 1 };

    // Act
    const trusted = isTrustedSender(fakeEvent(webContents, indexUrl), {
      webContents,
      indexUrl,
    });

    // Assert
    expect(trusted).toBe(true);
  });

  it("isTrustedSender rejects another webContents", () => {
    // Arrange
    const webContents = { id: 1 };

    // Act
    const trusted = isTrustedSender(fakeEvent({ id: 2 }, indexUrl), {
      webContents,
      indexUrl,
    });

    // Assert
    expect(trusted).toBe(false);
  });

  it("isTrustedSender rejects another frame URL", () => {
    // Arrange
    const webContents = { id: 1 };
    const noFrame = { sender: webContents, senderFrame: null };

    // Act
    const results = [
      isTrustedSender(fakeEvent(webContents, "https://example.invalid/"), {
        webContents,
        indexUrl,
      }),
      isTrustedSender(noFrame, { webContents, indexUrl }),
    ];

    // Assert
    expect(results).toEqual([false, false]);
  });

  it("isAllowedNavigation allows only the index.html file URL", () => {
    // Arrange
    const targets = [
      indexUrl,
      "https://example.invalid/",
      "file:///app/dist/renderer/other.html",
    ];

    // Act
    const results = targets.map((url) => isAllowedNavigation(url, indexUrl));

    // Assert
    expect(results).toEqual([true, false, false]);
  });
});
