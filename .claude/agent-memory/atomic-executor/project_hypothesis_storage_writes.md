---
name: hypothesis-storage-writes
description: Current Hypothesis releases write .hypothesis/ even with database=None; strategy restriction cannot prevent it (issue 42 preflight)
metadata:
  type: project
---

Found at the issue #42 preflight (2026-12-03), read from installed hypothesis 6.152 to 6.170 in sibling repo venvs:

- `HypothesisProvider._maybe_draw_constant` (in `internal/conjecture/providers.py`) runs on integer, float, string, and bytes draws (5% per draw). It calls `constants_from_module`, which writes `.hypothesis/constants/<hash>` through `tempfile.mkstemp` for every local module. `sampled_from`, `lists`, and `dates` all draw integers, so restricting strategies cannot prevent the write. Only `booleans` avoids it.
- `st.text(alphabet="...")` evaluates `charmap.categories()` in `OneCharStringStrategy.from_characters_args`, which writes `.hypothesis/unicode_data/` and `.hypothesis/tmp/`.
- `.hypothesis/` gets its own `.gitignore` containing `*`, so a Glob that respects gitignore can miss the directory. Check with `test -d .hypothesis`.
- The sibling repos iar-migration, mix-calculator, and rgf-forecast each have `.hypothesis/constants/`.

- Issue #42 resolution (spec amendment, 2026-12-03): ignore the cache with a root `/.hypothesis/` line in `.gitignore`. `git check-ignore -v .hypothesis/constants` matches even before the directory exists, but bare `.hypothesis` does not. A `git status` check alone is weak evidence, because Hypothesis's own inner `.gitignore` hides the directory without the root line; pair it with check-ignore.

**Why:** a spec that requires "no .hypothesis directory" while forbidding `HYPOTHESIS_STORAGE_DIRECTORY` cannot be met with the latest release.
**How to apply:** at preflight of any plan that adds property tests, require a version pin from before `hypothesis/internal/constants_ast.py` existed, or a spec amendment. See [[progress-hook-preflight-traps]].
