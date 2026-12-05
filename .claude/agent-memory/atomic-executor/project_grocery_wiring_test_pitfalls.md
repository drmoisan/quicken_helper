---
name: grocery-wiring-test-pitfalls
description: Pitfalls met when composing a service over lazy accessors and testing it (issue 70 P3-T6); private collaborators, file seams, multi-line python -c
metadata:
  type: project
---

When a plan asks a test to inspect the adapters of a composed service whose collaborators are private attributes, return the adapters from a public composition function (a frozen dataclass) and let the service builder wrap it.

**Why:** Pyright strict reports private attribute access in tests, and plans forbid suppressions. In issue 70 `compose_grocery_ports` returns `GroceryPorts`, and `build_grocery_service` wraps it.

**How to apply:**
- A wiring function whose adapters read files needs an injected file-store parameter (the categories `TextFileStore` with `MemoryFileStore` from `tests/categories/categories_support.py`), or its unit tests would read the local file system. Report the extra parameter as a signature note.
- Use `functools.partial` or `functools.cache` instead of a one-line local helper for a production default that no unit test calls; an uncalled helper body is an uncovered line in a 100% file.
- A multi-line `python -c "..."` in the worktree Bash produced no change and no error. Use the Edit tool, or a script file under SCRATCH run with a path argument.
- See [[project_test_purity_hook_urllib]]: a string literal naming the request submodule of `urllib` in a test file is refused by the purity hook, even inside an assertion about module names.
