import type {
  SidecarCommandResolution,
  SpawnOptions,
} from "../../../desktop/main/ports";
import {
  type LifecycleConfig,
  SidecarLifecycle,
} from "../../../desktop/main/sidecar-lifecycle";
import type { SidecarStatus } from "../../../desktop/shared/ipc/bridge-api";
import {
  createFakeLogger,
  FakeChildProcess,
  type FakeLogger,
} from "./fake-child-process";
import { FakeScheduler, flushPromises } from "./fake-scheduler";

/** The spawn options every harness resolution carries. */
export const harnessSpawnOptions: SpawnOptions = {
  cwd: "app-root",
  windowsHide: true,
  shell: false,
};

/** A lifecycle wired to fakes, with every published status and spawned child recorded. */
export interface LifecycleHarness {
  readonly lifecycle: SidecarLifecycle;
  readonly scheduler: FakeScheduler;
  readonly logger: FakeLogger;
  readonly statuses: SidecarStatus[];
  readonly children: FakeChildProcess[];
  readonly spawn: jest.Mock;
  /** The most recently spawned child. */
  current(): FakeChildProcess;
  /** The `state` values published so far. */
  states(): string[];
}

/** Options of createLifecycleHarness. */
export interface HarnessOptions {
  readonly resolution?: SidecarCommandResolution;
  readonly spawnThrows?: boolean;
  /** The value spawn throws when spawnThrows is true; an Error by default. */
  readonly spawnError?: unknown;
  readonly config?: Partial<LifecycleConfig>;
  /** Called after each status is recorded, for tests that react to a transition. */
  readonly onStatus?: (status: SidecarStatus) => void;
}

/** Create a lifecycle over a fake spawner, fake scheduler, and recording logger. */
export function createLifecycleHarness(
  options: HarnessOptions = {},
): LifecycleHarness {
  const scheduler = new FakeScheduler();
  const logger = createFakeLogger();
  const statuses: SidecarStatus[] = [];
  const children: FakeChildProcess[] = [];
  const spawn = jest.fn(() => {
    if (options.spawnThrows === true) {
      const failure: unknown = options.spawnError ?? new Error("spawn EACCES");
      throw failure;
    }
    const child = new FakeChildProcess();
    children.push(child);
    return child;
  });
  const resolution: SidecarCommandResolution = options.resolution ?? {
    ok: true,
    command: "python",
    args: ["-m", "quicken_helper.sidecar"],
    options: harnessSpawnOptions,
  };
  const lifecycle = new SidecarLifecycle({
    resolveCommand: () => resolution,
    spawn,
    timers: scheduler,
    logger,
    onStatus: (status) => {
      statuses.push(status);
      options.onStatus?.(status);
    },
    ...(options.config === undefined ? {} : { config: options.config }),
  });
  return {
    lifecycle,
    scheduler,
    logger,
    statuses,
    children,
    spawn,
    current: () => {
      const child = children.at(-1);
      if (child === undefined) {
        throw new Error("No child was spawned.");
      }
      return child;
    },
    states: () => statuses.map((status) => status.state),
  };
}

/** A handshake result with the given protocol version. */
export function handshakeResult(protocolVersion = "1.0"): unknown {
  return {
    protocol_version: protocolVersion,
    sidecar_version: "0.1.0",
    methods: ["system.ping", "convert.run"],
  };
}

/** Start the lifecycle and answer the handshake, leaving it in `ready`. */
export async function bringToReady(harness: LifecycleHarness): Promise<void> {
  harness.lifecycle.start();
  harness.current().respond("system.handshake", handshakeResult());
  await flushPromises();
}

/** Advance to the next ping and answer it with `ok`. */
export async function answerPing(harness: LifecycleHarness): Promise<void> {
  harness.scheduler.advanceBy(10000);
  harness.current().respond("system.ping", { status: "ok" });
  await flushPromises();
}

/** Advance past the next ping without answering it, so the ping times out. */
export async function missPing(harness: LifecycleHarness): Promise<void> {
  harness.scheduler.advanceBy(10000);
  harness.scheduler.advanceBy(5000);
  await flushPromises();
}
