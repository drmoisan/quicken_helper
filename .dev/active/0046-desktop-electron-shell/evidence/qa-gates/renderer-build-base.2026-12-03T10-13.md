# Renderer Build Base Evidence (Remediation Cycle 1, [P1-T3])

Timestamp: 2026-12-03T10-13
Command: npm run build:desktop; Grep `./assets/` in dist/renderer/index.html; Grep `"/assets/` in dist/renderer/index.html (count); git status --porcelain | grep -c 'dist/'
EXIT_CODE: 0
Output Summary: The build exits 0 and `dist/renderer/index.html` references the renderer entry through a relative `./assets/` URL; no root-absolute `/assets/` reference remains; the build leaves no tracked or untracked `dist/` path (F1).
- `npm run build:desktop`: exit 0 (renderer, main, and preload builds each print `built`; Vite prints a non-blocking `configLoader: 'native'` advisory for `vite.desktop.config.ts`, unchanged by this cycle).
- Grep `./assets/` in `dist/renderer/index.html`: 1 match, line 11: `<script type="module" crossorigin src="./assets/index-0dRcJvxs.js"></script>`.
- Grep `"/assets/` in `dist/renderer/index.html`: 0 matches.
- `git status --porcelain` filtered for `dist/`: 0 lines; `git check-ignore -v dist/renderer/index.html` reports `.gitignore` rule `/dist/`.
