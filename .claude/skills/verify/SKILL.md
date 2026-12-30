---
name: verify
description: "Verify changes to Reed across Python backend checks, Vue/Vite frontend checks, and live browser testing. Skip for docs-only edits."
user-invocable: true
---

Verify changes end to end before reporting completion. Automated checks run every time for code changes; interactive checks run when API, MCP, or frontend UI changed.

## Automated checks (always run)

1. **Backend lint & format:** From the repo root:
   - `ruff check .`
   - `ruff format --check .`
2. **Backend typecheck:** `mypy src/reed`
3. **Backend tests:** `pytest --cov=reed` (mirrors `.github/workflows/ci.yml`).
4. **Frontend tests & build (when `frontend/` changed):** From `frontend/`:
   - `npm test` (`vitest run`)
   - `npm run build` (`vite build`)
5. **Playwright E2E (when run):** Run any `npx playwright ...` command **standalone** (never chained with `&&`) so global `sandbox.excludedCommands` allows Chromium to launch on macOS.
6. **Single-seam check:** Confirm `kuzu` is imported and called only inside `src/reed/graph.py`.

## Interactive checks (when UI/CLI changed or requested)

7. **Live browser verification:** Start backend and frontend dev server (`cd frontend && npm run dev`) if not running. Open the app with **Claude in Chrome** and verify:
   - Zero new console errors or unhandled rejections.
   - Keyboard shortcuts (`j`, `k`, `m`, `s`, `?`) and both light/dark themes work cleanly.
   - External feed HTML renders safely through `DOMPurify` with no unexpected scripts or layout overflow.
8. **Try to break it:** Test empty feed/unread states, missing/invalid `X-API-Key` responses on REST/MCP endpoints, malformed feed URLs, and rapid `j`/`k` item navigation.

## Reporting

9. **Report accurately:** State exactly which backend, frontend, and interactive checks ran and what each showed (with exact error text if any). Note any skipped interactive checks in one line.
