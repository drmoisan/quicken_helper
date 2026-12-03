# Preflight Fixes

Timestamp: 2026-12-03T17-52
Plan: .dev/active/0069-target-walmart-sync-receipts/plan.2026-12-03T12-09.md

Each entry is an in-place edit of task text or plan preamble. No task was added, removed, or reordered, and no asserted value changed.

## Fix 1

- Location: `## Execution Terms`, code and test rules bullet
- Defect class: stale anchor
- Observation: `InlineExecutor` is defined in `quicken_helper/controllers/task_runner.py`; `tests/sidecar/sidecar_harness.py` imports it and defines `make_handler_context`.
- Change: the bullet now cites `make_handler_context` of `tests/sidecar/sidecar_harness.py` and `InlineExecutor` of `quicken_helper/controllers/task_runner.py`.

## Fix 2

- Location: `## Execution Terms`, Route bullet
- Defect class: validator-blind class (batch-budget exhaustion within one worktree)
- Observation: the plan creates more than three production Python files, and `.claude/hooks/enforce-python-batch-budget.ps1` denies the fourth in direct mode. The bullet named the large path without stating where the checkpoint must be.
- Change: one sentence states that execution runs in the item worktree that holds the orchestration checkpoint selecting the large route, with a reference to `## Batch Budget` of the `execution-environment` skill.

## Fix 3

- Location: [P1-T4] acceptance
- Defect class: literal formatting of an acceptance condition (meaning kept)
- Observation: the task itself writes `FEATURE/evidence/other/pypdf-premises.<timestamp>.md` and its task-check evidence, so "`git status --porcelain` shows no other change from this task" could not hold as written.
- Change: the condition now reads "no other path outside `FEATURE` changed by this task".

## Fix 4

- Location: [P5-T1] existing-test dispositions
- Defect class: validator-blind class (existing test outside the task's named set asserts the changed interface)
- Observation: the helper `bridgeWithDialogs` in `tests/desktop/renderer/convert/convertApiAdapter.test.ts` builds a `QuickenHelperApi` object literal with the six current members. `tsconfig.json` includes `tests/desktop`, so `npm run typecheck` fails once the interface gains two members.
- Change: the helper is named with the disposition "updated: the literal gains the two members from the fake".

## Fix 5

- Location: [P5-T2] existing-test dispositions
- Defect class: validator-blind class (existing test outside the task's named set constructs the changed type)
- Observation: `records a non-Error throw as text` and `handlers resolve and never reject` in `tests/desktop/main/ipc-handlers.test.ts` call `registerIpcHandlers` with a deps literal, which the type check rejects once `IpcHandlerDeps` gains the controllers. Only the second test was named, and only for the new channel.
- Change: both tests are named with the disposition "updated: the direct `registerIpcHandlers` call gains the fake controllers"; the assertion of the first is unchanged.

## Check of each fix against the rules the plan enforces

- No line number, commit identifier, host path, user name, or real data was introduced.
- No tool route or command recipe was restated; Fix 2 references the skill section by heading.
- Each fix is stated in neutral, literal wording.
- The plan validator was re-run after the edits (result recorded in the preflight return).
