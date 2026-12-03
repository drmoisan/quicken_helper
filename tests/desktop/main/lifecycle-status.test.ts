import {
  isSupportedProtocol,
  planRestart,
  readHandshake,
} from "../../../desktop/main/lifecycle-status";

describe("lifecycle-status", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("planRestart allows three restarts with growing backoff, then reports the limit", () => {
    // Arrange
    const backoff = (attempt: number): number => 1000 * attempt;

    // Act
    const decisions = [0, 1, 2, 3].map((count) =>
      planRestart(count, 3, backoff),
    );

    // Assert
    expect(decisions).toEqual([
      { kind: "restart", restartCount: 1, backoffMs: 1000 },
      { kind: "restart", restartCount: 2, backoffMs: 2000 },
      { kind: "restart", restartCount: 3, backoffMs: 3000 },
      { kind: "limit_reached" },
    ]);
  });

  it("isSupportedProtocol accepts major 1 only", () => {
    // Arrange
    const versions = ["1.0", "1.4", "2.0", "0.9", "10.0"];

    // Act
    const results = versions.map((version) => isSupportedProtocol(version));

    // Assert
    expect(results).toEqual([true, true, false, false, false]);
  });

  it("readHandshake reads a valid result and keeps only string methods", () => {
    // Arrange
    const result = {
      protocol_version: "1.0",
      sidecar_version: "0.1.0",
      methods: ["system.ping", 5],
    };

    // Act
    const ready = readHandshake(result);

    // Assert
    expect(ready).toEqual({
      kind: "ready",
      protocolVersion: "1.0",
      sidecarVersion: "0.1.0",
      methods: ["system.ping"],
    });
  });

  it("readHandshake rejects a malformed result", () => {
    // Arrange
    const candidates: unknown[] = [
      null,
      { protocol_version: "1.0" },
      { protocol_version: 1, sidecar_version: "x" },
    ];

    // Act
    const results = candidates.map((candidate) => readHandshake(candidate));

    // Assert
    expect(results).toEqual([undefined, undefined, undefined]);
  });
});
