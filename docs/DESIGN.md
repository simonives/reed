# Reed Design Principles

Durable visual, interaction, and accessibility standards for Reed's Vue 3 + Vite web interface (`frontend/`). Detailed flows and wireframes live in `docs/design/` (`principles.md`, `user-flows.md`, `user-patterns.md`, `wireframes.md`).

## Visual Language

- **Get out of the way:** Content is the UI. Navigation, metadata, and status chrome stay quiet until needed; unread counts do not flash or animate.
- **Two layouts only:** Default three-pane view (feeds, item list, reading pane) and optional single-stream "river of news" mode.
- **Light and dark themes:** First-class parity via CSS custom properties, defaulting to `prefers-color-scheme` with a user override in Settings.
- **Colour is never the sole signal:** Unread, starred, error, and feed-health states pair colour with weight, icons, labels, or position.

## Interaction & Motion

- **Keyboard-first:** Preserve fast single-key shortcuts (`j`, `k`, `Space`, `m`, `s`, `o`, `v`, `g+h/u/s`, `?`) with zero network blocking during item traversal.
- **Progressive disclosure:** Keep topic tags, author details, share actions, and graph results ("More like this", related topics) revealed on demand rather than crowding item lists.
- **Responsive baseline:** Usable on mobile viewports (reading pane fills screen, collapsible sidebar) with desktop reading as the primary surface.
- **Honour reduced motion:** Keep transitions subtle and respect `prefers-reduced-motion`.

## Accessibility Bar

- Maintain **WCAG 2.2 Level AA** contrast in both light and dark modes (`>= 4.5:1` normal text, `>= 3:1` large text and UI indicators).
- Use semantic HTML (`<article>`, `<nav>`, `<main>`, `<aside>`), clear `:focus-visible` indicators, proper ARIA labels/live regions, and keyboard access for every interactive control.
- Sanitise all rendered external feed HTML with `DOMPurify`.

## Design Mockups & Prototyping (Google Stitch)

- **Tool:** **Google Stitch** via MCP for exploring UI layouts, reading-pane refinements, and design-system iteration before implementing changes in `frontend/`.
- **Where it is connected:** Google AGY (CLI), Google Antigravity (Desktop), Claude Code (CLI), and Claude Desktop (**local sessions only**). It is not available in remote or cloud sessions.
- **Workflow:**
  1. Seed or update the Stitch project's design system from this file (`docs/DESIGN.md`) and `docs/design/principles.md` so mockups inherit Reed's quiet chrome, dual-theme parity, and WCAG 2.2 AA rules.
  2. Iterate on screen mockups in Stitch before editing Vue components.
  3. Treat Stitch HTML and screenshots as **reference mockups**, not drop-in production code. Implement approved changes inside `frontend/src/` using Vue 3, Pinia, `DOMPurify` sanitisation, existing CSS tokens, and keyboard-first handlers.
- **Artefact storage:** Keep raw exploratory screenshots and rejected mockups outside GitHub (never commit third-party captures; `docs/design/reference-not-committed/` stays gitignored).

## Testing Expectations for UI Changes

- Run `npm test` and `npm run build` inside `frontend/`.
- If running Playwright browser checks, execute `npx playwright ...` as a **standalone command** (never chained with `&&`).
- Verify live rendering, keyboard shortcuts, and console cleanliness in a real browser via **Claude in Chrome** before calling a frontend change complete.
