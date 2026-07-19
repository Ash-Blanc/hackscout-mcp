# HackScout MCP — usage guide

This guide covers running the server, wiring it into an MCP client, and the two main ways to use it: **scout agents** and **atomic tools**.

## Install

```bash
git clone https://github.com/Ash-Blanc/hackscout-mcp.git
cd hackscout-mcp
cp .env.example .env
uv sync
```

Keys in `.env` are optional. Empty keys still allow project analysis and deterministic agents; synthetic fixtures are available only through explicit `include_demo=true` walkthrough calls and are never live opportunities.

## Start the server

```bash
uv run hackscout-mcp
```

The process speaks MCP over **stdio** (typical for Cursor / Claude Desktop). Leave it running under your client’s process manager — don’t expect a browser UI.

### Verify without a client

```bash
uv run python scripts/demo_flow.py
```

That runs analyze → rank → neighbor peek against local seed data.

## Client configuration

### Cursor

Project or user MCP config:

```json
{
  "mcpServers": {
    "hackscout": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/absolute/path/to/hackscout-mcp",
        "hackscout-mcp"
      ],
      "env": {
        "AGNO_MODEL_PROVIDER": "openrouter",
        "AGNO_MODEL_ID": "openai/gpt-4.1-nano",
        "OPENROUTER_API_KEY": ""
      }
    }
  }
}
```

Use an **absolute** `--directory` path. Relative paths break when the client’s cwd isn’t the repo.

### Claude Desktop

Same `command` / `args` / `env` block under `mcpServers` in the Claude Desktop config file.

### Env vs config `env`

- `.env` in the repo is loaded by the process (`python-dotenv`) when you run from that directory.
- Client `env` overrides are useful when the client doesn’t inherit your shell environment.

## Resources (read-only context)

| URI | Contents |
|-----|----------|
| `hackscout://version` | Version + which integrations are enabled |
| `hackscout://scoring-framework` | Fit score weights / explanation template |
| `hackscout://scout-agents` | Agent catalog guidance |
| `hackscout://hackathons` | JSON list of verified, fresh hackathons in local storage |

## Path A — scout agents (preferred for multi-step goals)

1. Call `list_scout_agents` to see roles, modes, and required args.
2. Profile the project once: `analyze_project(...)` → keep `project_id`.
3. Run an agent:

   ```text
   run_scout_agent(
     agent_id="submission_advisor",
     mode="oracle",
     project_id="<id>",
     goal="Pick the best hackathon and a win plan"
   )
   ```

4. Re-fetch with `get_scout_run(run_id)` if you need the job later.

| Goal | Agent | Mode |
|------|--------|------|
| Find events | `opportunity_scout` | `quick` / `deep` |
| Score one target | `fit_strategist` | `quick` / `deep` |
| Gallery crowding | `gallery_intel` | `deep` |
| Past winner inspo | `winner_coach` | `deep` |
| Full win plan | `submission_advisor` | `oracle` |

**LLM for Agno (optional):** set `AGNO_MODEL_PROVIDER` + credentials. Defaults to Azure OpenAI (`gpt-4.1-nano`). Also supports **OpenRouter**, any **OpenAI-compatible** base URL, OpenAI, Anthropic, Google. See [llm-providers.md](llm-providers.md). Without credentials, runners stay deterministic.

## Path B — atomic tools (precise single steps)

Typical builder loop:

```text
discover_hackathon_urls(query="AI agent")
  → independently verified candidate URLs

verify_hackathon_url(url=...)
  → page evidence (also required for direct URLs)

ingest_hackathon_url(url=...)
  → verified hackathon_id

analyze_project(repo_url=..., pitch_text=...)
  → project_id

rank_best_targets(project_id, top_k=10)
  → ordered hackathons + score dims

suggest_track_strategy(project_id, hackathon_id)
  → track + positioning

build_winner_playbook(project_id, hackathon_id)
  → must-ship artifacts + inspo moves + judge checklist

extract_public_submissions(hackathon_id_or_url)
find_similar_submissions(project_id, hackathon_id_or_url)
suggest_differentiation_moves(project_id, hackathon_id_or_url)
```

Discovery helpers: `discover_hackathon_urls` (TinyFish Search + verification), `search_hackathons`, `verify_hackathon_url`, `get_hackathon_details`, `list_tracks`, `extract_rules_and_requirements`, `ingest_hackathon_url` (needs Firecrawl).

Monitoring: `watch_hackathon` → `refresh_gallery_state` / `diff_competitor_landscape` / `alert_submission_opportunity_changes`.

Full catalog: [tools.md](tools.md).

## Live enrichment (optional)

| Key | Enables |
|-----|---------|
| `FIRECRAWL_API_KEY` | `ingest_hackathon_url`, richer rules refresh |
| `TINYFISH_API_KEY` | Live `extract_public_submissions` when `use_live_extraction=true` |
| `APODEX_API_KEY` | Extra signals on `score_project_fit(..., enrich=true)` / agent `enrich=true` |

If a key is missing, tools return explicit guidance or an explicit live-extraction failure. Cached fixtures are never represented as live data.

## Storage

SQLite at `HACKSCOUT_DB_PATH` (default `./data/hackscout.db`). Synthetic fixtures are ensured on first tool use for local demos but are excluded from default discovery. The `data/` directory is gitignored — local only.

## Guardrails

- Competitor intelligence uses **public** gallery pages only.
- Winner playbooks are strategy/inspiration — adapt patterns; don’t copy brands or private assets.
- Prefer verified tool outputs over hallucinating hackathon lists. An empty live set means no current verified records are indexed yet.

## Troubleshooting

| Symptom | Check |
|---------|--------|
| Client can’t start server | Absolute `--directory`; `uv` on PATH; Python 3.12+ |
| Empty / tiny hackathon set | Verify + ingest public event URLs; default search intentionally excludes demo and stale records |
| Agents feel “dumb” | Deterministic fallback without an LLM — configure a provider in [llm-providers.md](llm-providers.md) |
| Gallery extraction thin | Set `TINYFISH_API_KEY` and use `use_live_extraction=true`; a failure is reported rather than substituted with fixtures |
| Ingest fails | First check `verify_hackathon_url`; ingestion then needs `FIRECRAWL_API_KEY` |
