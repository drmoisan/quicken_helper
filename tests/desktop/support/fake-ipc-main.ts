import type {
  IpcInvokeEventLike,
  IpcInvokeHandler,
  IpcMainLike,
} from "../../../desktop/main/ports";

/**
 * Fake `ipcMain` that records `handle` registrations and invokes them with a fake event
 * whose `sender` and `senderFrame.url` the test chooses.
 */
export class FakeIpcMain implements IpcMainLike {
  private readonly handlers = new Map<string, IpcInvokeHandler>();

  /** The registered channels, in registration order. */
  get channels(): string[] {
    return [...this.handlers.keys()];
  }

  handle(channel: string, handler: IpcInvokeHandler): void {
    this.handlers.set(channel, handler);
  }

  /**
   * Invoke the handler of `channel` as the given sender.
   *
   * @param channel The channel to invoke.
   * @param event The fake sender `webContents` and frame URL.
   * @param args The arguments the renderer passed.
   * @returns The handler's resolved value.
   */
  async invoke(
    channel: string,
    event: IpcInvokeEventLike,
    ...args: unknown[]
  ): Promise<unknown> {
    const handler = this.handlers.get(channel);
    if (handler === undefined) {
      throw new Error(`No handler is registered for ${channel}.`);
    }
    return handler(event, ...args);
  }
}

/** Build a fake invoke event. */
export function fakeEvent(sender: unknown, url: string): IpcInvokeEventLike {
  return { sender, senderFrame: { url } };
}
