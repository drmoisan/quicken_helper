/** A listener as `ipcRenderer.on` receives it: the IPC event, then the payload. */
export type FakeRendererListener = (event: unknown, ...args: unknown[]) => void;

/**
 * Fake `ipcRenderer` that records `invoke`, `on`, and `removeListener` calls. `invoke`
 * resolves with the value the test set for the channel; `emit` calls the listeners of a
 * channel with a fake IPC event and the payload.
 */
export class FakeIpcRenderer {
  readonly invokeCalls: { channel: string; args: unknown[] }[] = [];
  readonly removed: { channel: string; listener: FakeRendererListener }[] = [];
  readonly fakeEvent = { kind: "ipc-event" };
  private readonly replies = new Map<string, unknown>();
  private readonly listeners = new Map<string, FakeRendererListener[]>();

  /** Set the value `invoke` resolves with for `channel`. */
  reply(channel: string, value: unknown): void {
    this.replies.set(channel, value);
  }

  invoke(channel: string, ...args: unknown[]): Promise<unknown> {
    this.invokeCalls.push({ channel, args });
    return Promise.resolve(this.replies.get(channel));
  }

  on(channel: string, listener: FakeRendererListener): this {
    this.listeners.set(channel, [
      ...(this.listeners.get(channel) ?? []),
      listener,
    ]);
    return this;
  }

  removeListener(channel: string, listener: FakeRendererListener): this {
    this.removed.push({ channel, listener });
    this.listeners.set(
      channel,
      (this.listeners.get(channel) ?? []).filter((item) => item !== listener),
    );
    return this;
  }

  /** The listeners currently registered for `channel`. */
  listenersOf(channel: string): FakeRendererListener[] {
    return this.listeners.get(channel) ?? [];
  }

  /** Call every listener of `channel` with the fake event and `payload`. */
  emit(channel: string, payload: unknown): void {
    for (const listener of this.listenersOf(channel)) {
      listener(this.fakeEvent, payload);
    }
  }
}
