# HackScout MCP Architecture

## Layers

1. **Ingestion** — Firecrawl for event pages; TinyFish for dynamic public galleries.
2. **Normalization** — Pydantic models (`Hackathon`, `Track`, `ProjectProfile`, `PublicSubmission`, `FitScore`).
3. **Project understanding** — README/pitch/repo heuristics → structured profile.
4. **Fit scoring** — Weighted transparent dimensions (theme, stack, feasibility, sponsor, novelty, competitive pressure).
5. **Competitor intelligence** — Public gallery extraction, embeddings, clustering, differentiation.
6. **Recommendation** — Ranked targets, track strategy, go/no-go narratives.
7. **Scout agents** — Agno `Agent` / `Team` over the same domain tools, with deterministic fallbacks.
8. **MCP interface** — FastMCP tools, resources, and prompt-backed resources.

```text
MCP client (Cursor / Claude / …)
        │ stdio
        ▼
   app/main.py  (FastMCP)
        │
        ├─ app/tools/*          thin tool handlers
        ├─ app/agents/*         scout agents (Agno + runners)
        ├─ app/services/*       ranking, clients, seed, playbook
        ├─ app/models/*         Pydantic schemas
        └─ app/storage/*        SQLite repositories
```

## Storage

SQLite at `HACKSCOUT_DB_PATH` (default `./data/hackscout.db`) holds hackathons, projects, submissions, fit scores, watch snapshots, and scout run records as implemented by the repository layer.

Seed data (`app/services/seed_data.py`) loads on first repository use so offline demos and CI stay green without API keys.

## Guardrails

Competitor tools only analyze intentionally public gallery pages. No auth bypass.

## Winner Playbook

Past editions are linked via `hackathon.metadata.series_id` / `prior_edition_id`.
Winning submissions set `is_winner`, `award`, `placement`, and `win_signals`.
`build_winner_playbook` mines those patterns and maps them onto the current project.

## Scout agents (Agno + Nia-inspired)

Primary runtime: **[Agno](https://docs.agno.com)** Agents/Teams. Role design inspired by
[docs.trynia.ai](https://docs.trynia.ai) (specialized agents, Document Agent, Oracle phases).

| Piece | Implementation |
|-------|----------------|
| Domain tools | `app/agents/toolkit.py` (`@tool` over HackScout storage) |
| Model factory | `app/agents/models.py` — Azure / OpenRouter / OpenAI-compatible / … |
| Agent factory | `app/agents/factory.py` — Agno `Agent` / `Team` |
| Structured out | `ScoutReport` via Agno `output_schema` |
| Orchestrator | `submission_advisor` = Agno `Team(mode=coordinate)` |
| Fallback | `app/agents/runners/*` when no LLM key |
| MCP surface | `list_scout_agents`, `run_scout_agent`, `get_scout_run` |

Provider setup for users: [llm-providers.md](llm-providers.md).

## Demo loop

1. `analyze_project` → `project_id`
2. `rank_best_targets`
3. `suggest_track_strategy` on top target
4. `build_winner_playbook` for past-edition / similar-winner strategy
5. `extract_public_submissions` → `find_similar_submissions` / `suggest_differentiation_moves`

Or collapse steps 2–5 into `run_scout_agent(agent_id="submission_advisor", mode="oracle", ...)`.

## Related docs

- [usage.md](usage.md) — install, client config, workflows
- [tools.md](tools.md) — tool catalog
- [../CONTRIBUTING.md](../CONTRIBUTING.md) — how to change this safely
