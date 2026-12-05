---
name: jsdom-and-renderer-test-pitfalls
description: Renderer Jest tests here run jsdom without TextEncoder; shipped ORDER_SOURCES panels mount in App tests; unbound-method on spy members
metadata:
  type: project
---

- jsdom test files (`@jest-environment jsdom`) have no `TextEncoder`; build bytes with `Uint8Array.from(text, (c) => c.charCodeAt(0))`. Node-environment tests have it.
- A fake object whose method is a `jest.fn` and is later asserted as `expect(obj.method)` fails `@typescript-eslint/unbound-method`; return the spy separately (`{ file, read }`).
- Global Jest threshold glob means a partial `--coverage` run fails on files outside the selection (e.g. `desktop/shared/clock.ts`); report which file caused exit 1.
- A Bash call that mixes a `for` loop and `git diff` is refused by the worktree isolation guard; run git as its own plain command.

**Why:** each cost a restart in issue 69 Phase 5.
**How to apply:** check these before writing renderer tests or combined shell commands. Related: [[ts-test-fs-reads-no-suppression]], [[packaging-and-hook-pitfalls]].
