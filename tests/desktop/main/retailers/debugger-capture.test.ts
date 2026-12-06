import type { CaptureEnvelope } from "../../../../desktop/main/retailers/capture-filter";
import {
  createDebuggerCapture,
  type CaptureSink,
} from "../../../../desktop/main/retailers/debugger-capture";
import { flushPromises } from "../../support/fake-scheduler";
import { FakeDebugger } from "../../support/fake-retailer-window";
import {
  SYNTHETIC_API_HOST,
  SYNTHETIC_HOST,
  syntheticProfile,
} from "../../support/synthetic-retailer-profile";

/** A sink that records every report. */
class RecordingSink implements CaptureSink {
  readonly captures: CaptureEnvelope[] = [];
  readonly documentStatuses: number[] = [];
  readonly ruleStatuses: [string, number][] = [];
  bodiesFinished = 0;
  detaches = 0;

  onCapture(capture: CaptureEnvelope): void {
    this.captures.push(capture);
  }

  onDocumentStatus(status: number): void {
    this.documentStatuses.push(status);
  }

  onRuleStatus(ruleId: string, status: number): void {
    this.ruleStatuses.push([ruleId, status]);
  }

  onBodyFinished(): void {
    this.bodiesFinished += 1;
  }

  onDetach(): void {
    this.detaches += 1;
  }
}

const historyUrl = `https://${SYNTHETIC_API_HOST}/v1/order_history`;
const json = "application/json";

/** Create a started capture over a fake debugger. */
async function startedCapture(): Promise<{
  debuggerPort: FakeDebugger;
  sink: RecordingSink;
  capture: ReturnType<typeof createDebuggerCapture>;
}> {
  const debuggerPort = new FakeDebugger();
  const sink = new RecordingSink();
  const capture = createDebuggerCapture(debuggerPort, syntheticProfile(), sink);
  await capture.start();
  return { debuggerPort, sink, capture };
}

describe("createDebuggerCapture", () => {
  it("requests a body only for an accepted response", async () => {
    // Arrange
    const { debuggerPort, sink, capture } = await startedCapture();

    // Act
    debuggerPort.respond(
      "r1",
      { url: historyUrl, status: 200, mimeType: json },
      { body: '{"orders": []}' },
    );
    debuggerPort.respond(
      "r2",
      { url: historyUrl, status: 200, mimeType: json },
      { finish: false },
    );
    const pendingBeforeFinish = capture.pendingBodyCount;
    await flushPromises();

    // Assert
    expect(debuggerPort.commands[0]?.method).toBe("Network.enable");
    expect(debuggerPort.bodyRequests).toEqual(["r1"]);
    expect(sink.captures).toEqual([
      { kind: "json", rule: "order_history", body: '{"orders": []}' },
    ]);
    expect(pendingBeforeFinish).toBe(2);
    expect(capture.pendingBodyCount).toBe(1);
    expect(sink.bodiesFinished).toBe(1);
  });

  it("never requests a body outside the allowlist", async () => {
    // Arrange
    const { debuggerPort, sink } = await startedCapture();

    // Act: a foreign host, a non-rule path, a wrong MIME type, a non-200 status, and a
    // failed load of an accepted response.
    debuggerPort.respond("a", {
      url: "https://other.invalid/v1/order_history",
      status: 200,
      mimeType: json,
    });
    debuggerPort.respond("b", {
      url: `https://${SYNTHETIC_HOST}/account`,
      status: 200,
      mimeType: "text/html",
    });
    debuggerPort.respond("c", {
      url: historyUrl,
      status: 200,
      mimeType: "text/html",
    });
    debuggerPort.respond("d", { url: historyUrl, status: 500, mimeType: json });
    debuggerPort.respond(
      "e",
      { url: historyUrl, status: 200, mimeType: json },
      { finish: false },
    );
    debuggerPort.emit("Network.loadingFailed", { requestId: "e" });
    debuggerPort.emit("Network.loadingFinished", { requestId: "e" });
    debuggerPort.emit("Network.responseReceived", { requestId: "f" });
    await flushPromises();

    // Assert
    expect(debuggerPort.bodyRequests).toEqual([]);
    expect(sink.captures).toEqual([]);
  });

  it("reports capture-rule statuses", async () => {
    // Arrange
    const { debuggerPort, sink } = await startedCapture();

    // Act
    debuggerPort.respond(
      "doc",
      {
        url: `https://${SYNTHETIC_HOST}/orders`,
        status: 403,
        mimeType: "text/html",
      },
      { type: "Document" },
    );
    debuggerPort.respond("r1", {
      url: historyUrl,
      status: 401,
      mimeType: json,
    });
    debuggerPort.respond("r2", {
      url: `https://${SYNTHETIC_API_HOST}/v1/profile`,
      status: 429,
      mimeType: json,
    });
    await flushPromises();

    // Assert
    expect(sink.documentStatuses).toEqual([403]);
    expect(sink.ruleStatuses).toEqual([["order_history", 401]]);
  });

  it("reports detach", async () => {
    // Arrange
    const { debuggerPort, sink, capture } = await startedCapture();

    // Act
    debuggerPort.emitDetach();
    debuggerPort.emitDetach();
    debuggerPort.respond(
      "late",
      { url: historyUrl, status: 200, mimeType: json },
      { body: "{}" },
    );
    await flushPromises();

    // Assert: one report, and nothing is read after the detach.
    expect(sink.detaches).toBe(1);
    expect(debuggerPort.bodyRequests).toEqual([]);
    expect(capture.pendingBodyCount).toBe(0);
  });

  it("stop detaches without reporting, and a failed attach resolves false", async () => {
    // Arrange
    const { debuggerPort, sink, capture } = await startedCapture();
    const blocked = new FakeDebugger();
    blocked.attachError = new Error("Another debugger is already attached");
    const blockedCapture = createDebuggerCapture(
      blocked,
      syntheticProfile(),
      new RecordingSink(),
    );

    // Act
    capture.stop();
    debuggerPort.emitDetach();
    const started = await blockedCapture.start();
    blockedCapture.stop();

    // Assert
    expect(debuggerPort.isAttached()).toBe(false);
    expect(sink.detaches).toBe(0);
    expect(started).toBe(false);
  });

  it("start reuses a debugger that is already attached", async () => {
    // Arrange
    const debuggerPort = new FakeDebugger();
    debuggerPort.attach();
    const attachSpy = jest.spyOn(debuggerPort, "attach");
    const capture = createDebuggerCapture(
      debuggerPort,
      syntheticProfile(),
      new RecordingSink(),
    );

    // Act
    const started = await capture.start();

    // Assert
    expect(started).toBe(true);
    expect(attachSpy).not.toHaveBeenCalled();
    expect(debuggerPort.commands.map((command) => command.method)).toEqual([
      "Network.enable",
    ]);
  });

  it("skips a body the page discarded and decodes a base64 body", async () => {
    // Arrange
    const { debuggerPort, sink } = await startedCapture();
    const original = debuggerPort.sendCommand.bind(debuggerPort);
    jest
      .spyOn(debuggerPort, "sendCommand")
      .mockImplementation((method, params) => {
        if (params?.requestId === "b64") {
          return Promise.resolve({
            body: Buffer.from("{}", "utf8").toString("base64"),
            base64Encoded: true,
          });
        }
        return params?.requestId === "no-text"
          ? Promise.resolve({ base64Encoded: false })
          : original(method, params);
      });

    // Act
    debuggerPort.respond("gone", {
      url: historyUrl,
      status: 200,
      mimeType: json,
    });
    debuggerPort.respond("no-text", {
      url: historyUrl,
      status: 200,
      mimeType: json,
    });
    debuggerPort.respond("b64", {
      url: historyUrl,
      status: 200,
      mimeType: json,
    });
    await flushPromises();

    // Assert
    expect(sink.captures).toEqual([
      { kind: "json", rule: "order_history", body: "{}" },
    ]);
    expect(sink.bodiesFinished).toBe(3);
  });
});
