# Reed Product Principles

Reed is a self-hosted, open-source (AGPL-3.0-or-later) single-user RSS reader with a graph-native data model (Kuzu), a public REST API, and a first-class MCP server.

Detailed architecture lives in `ARCHITECTURE.md`; milestones and roadmap live in `docs/roadmap/milestones.md`. This file captures durable product principles and trade-off rules.

## Core Audience & Purpose

- **Primary users:** Single-user operators and readers who want Google Reader-calibre speed and keyboard control on hardware they control, paired with API and MCP access for research and automation.
- **Core promise:** Fast, distraction-free reading with graph-backed discovery (topics, similarity, timelines) and zero cloud lock-in.

## Product Invariants

1. **Single seam rule:** `src/reed/graph.py` is the only module that imports or calls Kuzu. API routers, the MCP server, and the poller go exclusively through `graph.py`.
2. **Natural primary keys:** `Feed` is keyed by `url`, `Item` by `guid`, each carrying a UUID `id` as the public/API identifier.
3. **Consistent API envelope:** Success responses use `{"data": ..., "meta": ...}`; errors use `{"error": {"code": ..., "message": ..., "detail": ...}}`.
4. **Content first & keyboard parity:** Reading speed and keyboard-driven queue triage are core product features, not polish.
5. **Security by default:** API key authentication (`X-API-Key`), strict URL/fetch guards, sanitised HTML rendering (`DOMPurify`), and `SECURITY.md` boundaries stay enforced.

## Non-Goals

- Multi-tenant SaaS hosting, social feeds, or advertising/tracking.
- Competing dashboard/magazine/tile layouts that clutter the reading pane.
- Bypassing `graph.py` or shipping unreviewed third-party UI dependencies.

## Decision Rubric

When trade-offs arise, prioritise in this order:

1. **Correctness, data integrity & security** over convenience.
2. **Reading speed & keyboard ergonomics** over decorative chrome.
3. **Accessibility (WCAG 2.2 AA)** across light and dark modes over visual flair.
4. **Simplicity & single-user maintainability** over speculative multi-tenant abstraction.
