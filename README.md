# Reed

[![Licence](https://img.shields.io/badge/Licence-AGPL_3.0-blue.svg)](https://github.com/simonives/reed/blob/main/LICENSE)
![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)
[![CI Status](https://github.com/simonives/reed/actions/workflows/ci.yml/badge.svg)](https://github.com/simonives/reed/actions/workflows/ci.yml) ![Status](https://img.shields.io/badge/status-pre--release-orange.svg)

> **BETA.** Reed is public and usable today, but pre-1.0.0. Expect breaking changes before the v1.0.0 tag. See [Roadmap to v1.0.0](#roadmap-to-v100) below for what's left.

A self-hosted, open-source RSS reader with a graph-native data model, public REST API, and first-class MCP server.

## What is Reed?

Reed is a single-user, self-hosted RSS reader built for simplicity and developer access. It uses a graph database ([Kuzu](https://kuzudb.com)) to model relationships between feeds, articles, authors, topics, and tags — making it traversable by AI tools via a built-in MCP server.

## Why I built Reed

My daily reading routine runs through an AI-assisted second brain, and RSS never fit into it cleanly. The reader I was using kept decent API access behind a paid tier, and even then, its data model — and every competitor's, FOSS or commercial — was a flat list of articles. None of them were built with AI clients as a first-class consumer, so there was no way to hand an agent something richer than "here are some unread items."

Reed exists to fix that. Feeds, articles, authors, topics, and tags are nodes and edges in a graph, not rows in a table, so an AI client can traverse relationships — hop from an item to its topics, to related topics, to related items across other feeds — instead of just paging through a list. It started as a weekend prototype and has grown into a daily driver.

## Status

Public beta, pre-1.0.0. Milestones M0 through M6 are complete: foundation, walking skeleton, usable reader, migration-ready, graph alive (topic extraction, similarity graph), full API and integrations (share sheet, export/import, topics API), and a 27-tool MCP server exposing the whole graph to AI clients over stdio and HTTP. See [`docs/roadmap/milestones.md`](docs/roadmap/milestones.md) for the live status, and the roadmap sections below for what's left before v1.0.0.

## Design goals

- Simple, fast RSS reading UI
- Fully public REST API (first-class, not an afterthought)
- MCP server for AI client integration and graph traversal
- Single-user, self-hosted — no SaaS, no cloud service
- Zero operational overhead — one `docker-compose up` to run

## Technology

- **Python** — application language across all components
- **Kuzu** — embedded graph database
- **FastAPI** — REST API and OpenAPI documentation
- **FastMCP** — MCP server
- **Vue 3 + Vite** — web UI (three-pane reader, keyboard-first)
- **GitHub Releases + `uv`** — primary distribution and lockfile-pinned deployment (optional local `Dockerfile` included)

## Self-hosting

Reed v1.0.0 is distributed directly via GitHub (source repository and GitHub Releases with built packages and CycloneDX SBOM). Run it with `uv`:

```bash
git clone https://github.com/simonives/reed
cd reed
uv sync --frozen
cp .env.example .env   # add your REED_API_KEY
uv run --frozen reed serve
```

Or build the container image locally from the included `Dockerfile`:

```bash
git clone https://github.com/simonives/reed
cd reed
docker build -t reed:local .
cp .env.example .env   # add your REED_API_KEY
docker compose up
```

Either way, `REED_API_KEY` is required on startup (Reed fails closed if it is unset or blank; local development without auth requires explicitly setting `REED_ALLOW_INSECURE_NO_AUTH=true`). Reed v1.0.0 targets single-user self-hosting on a LAN, private overlay (such as Tailscale), or behind your own TLS reverse proxy. See [`.env.example`](.env.example) and [`CONTRIBUTING.md`](CONTRIBUTING.md) for local development setup.

## Roadmap to v1.0.0

What's left before the beta label comes off:

- **Website:** live at [simonives.github.io/reed](https://simonives.github.io/reed/).
- **Release pipeline:** hardened for GitHub-only distribution (least-privilege jobs, SHA-pinned Actions, tag/version verification, and runtime-only CycloneDX SBOM).
- **Self-hosted auth:** fail-closed `REED_API_KEY` enforcement on startup and per-request, with explicit `REED_ALLOW_INSECURE_NO_AUTH=true` opt-in for local dev (one-click public cloud targets retired from v1.0.0).

Track live progress in [`docs/roadmap/milestones.md`](docs/roadmap/milestones.md) and the repository's Issues and Milestones.

## Roadmap after v1.0.0

Ideas already scoped for consideration after the initial release. None are commitments yet.

- **PyPI distribution (`reed-rss`):** revisit publishing to PyPI after v1.0.0 if external demand warrants it.

- **User-maintained watch lists:** a standing set of topics or descriptions of interest that flags new incoming items matching those concerns, independent of which feed or topic-extraction path they arrived through.
- **Saved graph traversal views:** named, reusable graph queries beyond the current ad hoc traversal tools.
- **Author and co-authorship modelling:** treating authors as first-class graph entities with their own relationships, not just item metadata.
- **Scheduled discovery:** an opt-in feature to periodically scan for new content beyond the feeds a user already subscribes to, rather than being limited to what has already been ingested.

See `docs/roadmap/open-decisions.md` in the repository for the full design-question backlog these are drawn from.

## Licence

AGPL v3
