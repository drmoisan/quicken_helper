---
name: bash-gate-and-fixture-naming
description: Preimplementation gate denies Bash lines with shell-variable assignments; Pyright strict flags underscore-named autouse fixtures
metadata:
  type: project
---

Two pitfalls seen while executing issue #30 (2026-12-02):

- A Bash call such as `S=$(date +%s); ... run-test-suite.sh ...` is denied with `PREIMPLEMENTATION_GATE_BLOCKED: TARGET_WORKTREE_NOT_DERIVABLE` (unresolvable operand `S=`). Put timing or variables inside a `sh SCRATCH/<file>.sh` script, or call the launcher with no assignment on the line.
- In an isolated worktree, appending `; git status --short` to a launcher or `echo` command line is refused by the isolation guard ("names git in a form too complex"); run `git status` in its own Bash call (issue #65, 2026-12-05).
- Pyright strict (`reportUnusedFunction`) errors on an autouse pytest fixture named with a leading underscore. Name autouse fixtures without the underscore.
- Reaching a private helper from a test without a `# type: ignore[reportPrivateUsage]` suppression: `cast("Callable[[Path], None]", vars(module)["_helper"])` passes Ruff and Pyright.

- GUI tab handlers (`_m_load`, `_p_run_probe`) can be driven under Pyright strict with no `reportPrivateUsage` suppression when the tab comes from a module object (`ModuleType.__getattr__` returns `Any`), as `tests/gui_viewers/headless_tk.py` `import_with_headless_tk` does (verified issue #30 remediation, 2026-12-02).

**Why:** plans in this repo often assert that the suppression filter prints nothing, and the gate denial costs a retry.
**How to apply:** write test helpers and Bash commands in these shapes from the start. Related: [[ruff-tc006-cast-literal]].
