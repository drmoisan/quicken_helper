---
name: ruff-tc006-cast-literal
description: Ruff TC006 in this repo rejects unquoted typing.cast types; plan literals like `cast(Path` cannot pass with a clean Ruff run
metadata:
  type: project
---

The repository Ruff config selects `TCH`, so TC006 flags `cast(Path, x)`; only `cast("Path", x)` passes. No `# noqa` and no `pyproject.toml` change are allowed in the usual feature constraints.

**Why:** Issue #26 execution stopped at [P3-T2] (2026-12-02) because check C8 asserted the literal `cast(Path`, which cannot coexist with Ruff.

**How to apply:** During preflight, flag any acceptance literal that asserts an unquoted `cast(` type as a defect; use `cast("Path"` in tests.

Same class: Ruff B010 rejects `setattr(module, "Name", value)` with a constant name (verified 2026-12-02, issue #30 remediation preflight). Stub-module attributes pass Ruff and Pyright strict as `vars(module)["Name"] = value` or a `setattr(module, name, value)` loop over a mapping.
