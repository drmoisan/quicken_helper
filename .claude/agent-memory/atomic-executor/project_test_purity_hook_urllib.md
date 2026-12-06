---
name: project-test-purity-hook-urllib
description: The Python test purity hook refuses the text urllib.request in any test file, and the Bash gate refuses PIPESTATUS
metadata:
  type: project
---

`check-python-test-purity.ps1` denies a Write of a test file whose text contains `urllib.request` (also `import requests`, `import httpx`, `import socket`, `from http.client`, `import subprocess`, `tempfile`), even when the import only types a recorded object.

**Why:** the hook matches text patterns, not behavior. In issue #70 Phase 1 the BLS test file was refused for typing a recorded `urllib.request.Request`.

**How to apply:** design an HTTP seam so tests never name the module: the opener takes `(url, body, timeout)` and the production default builds the request; the test of the default opener patches the name imported into the production module (`monkeypatch.setattr(module, "urlopen", fake)`). `urllib.error` is not matched. Related: the Bash preimplementation gate refuses `${PIPESTATUS[0]}` ("unresolvable operand"); print exit codes with `echo NAME_EXIT=$?` directly after an unpiped command. See [[project-bash-gate-and-fixture-naming]].
